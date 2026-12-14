"""Test tính năng 2: hai tool đọc dữ liệu giả JSON."""
import json

import pytest

from helpdesk.tools import SCHEMAS, TOOLS, _parse_heights, tra_don_hang, tra_ton_kho


# ---------- tra_don_hang ----------

def test_tra_don_hang_found():
    r = tra_don_hang("DT1024")
    assert r["trang_thai"] == "dang_giao"
    assert r["ngay_giao_du_kien"] == "2027-01-28"
    assert r["tong_tien_vnd"] == 3850000
    assert any("Đào thế Nhật Tân 1m5" in s for s in r["san_pham"])


def test_tra_don_hang_normalizes_id():
    assert tra_don_hang("dt 1031")["order_id"] == "DT1031"


def test_tra_don_hang_hides_private_data():
    """Observation gọn và không lộ dữ liệu cá nhân: SĐT bị che, không có địa chỉ đầy đủ, tên khách."""
    r = tra_don_hang("DT1024")
    assert r["phone_dat_hang"] == "0912***678"
    assert "dia_chi" not in r and "ten_khach" not in r


@pytest.mark.parametrize("order_id", ["DT9999", "12", "", "DT10245"])
def test_tra_don_hang_errors_have_hint(order_id):
    r = tra_don_hang(order_id)
    assert "error" in r and r["goi_y"]


# ---------- tra_ton_kho ----------

@pytest.mark.parametrize("text, cm", [("1m5", 150), ("1m50", 150), ("1.5m", 150), ("1,5m", 150),
                                      ("2m", 200), ("150cm", 150), ("1m2", 120)])
def test_parse_heights(text, cm):
    assert _parse_heights(text) == [cm]


@pytest.mark.parametrize("query, skus", [
    ("đào thế cao khoảng 1m5", ["DTH-150"]),
    ("Đào thế", ["DTH-120", "DTH-150", "DTH-200"]),
    ("dao the 2m", ["DTH-200"]),
    ("đào cành", ["DCA-180"]),
    ("Chậu sứ", ["CSU-040"]),
])
def test_tra_ton_kho_matches(query, skus):
    assert [p["sku"] for p in tra_ton_kho(query)["ket_qua"]] == skus


def test_tra_ton_kho_out_of_stock_flag():
    p = tra_ton_kho("đào thế 2m")["ket_qua"][0]
    assert p["so_luong_con"] == 0 and p["tinh_trang"] == "het_hang"


def test_tra_ton_kho_caps_results():
    r = tra_ton_kho("đào")
    assert r["so_ket_qua"] > len(r["ket_qua"]) == 5


@pytest.mark.parametrize("query", ["mai vàng", "", "xyz"])
def test_tra_ton_kho_not_found_lists_catalog(query):
    r = tra_ton_kho(query)
    assert "error" in r and "Đào thế Nhật Tân 1m5" in r["goi_y"]


# ---------- registry ----------

def test_registry_and_schemas_match():
    """TOOLS (tên -> hàm) và SCHEMAS (gửi cho model) phải luôn khớp nhau."""
    assert {s["function"]["name"] for s in SCHEMAS} == set(TOOLS)


def test_results_are_json_serializable():
    for r in (tra_don_hang("DT1024"), tra_don_hang("DT9999"), tra_ton_kho("đào"), tra_ton_kho("mai")):
        json.dumps(r, ensure_ascii=False)
