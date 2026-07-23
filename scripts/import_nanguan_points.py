import json
import re
import sqlite3
import time
from pathlib import Path

import openpyxl


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "南关资料"
DB_PATHS = [ROOT / "database" / "alexiugis.db"]
REGION = "南关"

FILES = {
    "underground": DATA_DIR / "2026南关区地下空间（南关区501处）7.17(1).xlsx",
    "danger": DATA_DIR / "2026南关区CD级危房20.xlsx",
    "waterlogging": DATA_DIR / "2026南关区城区易积水点位清单.xlsx",
    "material": DATA_DIR / "2026南关区物资储备清单.xlsx",
    "team": DATA_DIR / "2026南关区防汛抢险救援队伍调度联系卡.xlsx",
}

LAYER_BY_KIND = {
    "underground": "地下空间",
    "danger": "危房隐患",
    "waterlogging": "易积水点位",
    "material": "应急物资仓库",
    "team": "防汛抢险救援队伍",
}

UNIT_TYPE_BY_KIND = {
    "underground": "地下空间",
    "danger": "危房",
    "waterlogging": "易积水点",
    "material": "物资仓库",
    "team": "救援队伍",
}

SOURCE_BY_KIND = {
    "underground": "南关区地下空间（南关区501处）",
    "danger": "南关区CD级危房20",
    "waterlogging": "南关区城区易积水点位清单",
    "material": "南关区物资储备清单",
    "team": "南关区防汛抢险救援队伍调度联系卡",
}

SPECIALIZED_TABLE_BY_KIND = {
    "underground": "underground_spaces",
    "danger": "dangerous_houses",
    "waterlogging": "waterlogging_points",
    "material": "emergency_material_warehouses",
    "team": "flood_rescue_teams",
}


def clean(value):
    if value is None:
        return ""
    return str(value).strip()


def as_float(value):
    text = clean(value).replace("°E", "").replace("°N", "")
    match = re.search(r"[-+]?\d{2,3}(?:\.\d+)?", text)
    return float(match.group(0)) if match else None


def coordinate_text(value):
    number = as_float(value)
    return "" if number is None else str(number)


def rows_from_sheet(ws, header_row):
    headers = [clean(cell.value) for cell in ws[header_row]]
    rows = []
    for row in ws.iter_rows(min_row=header_row + 1, values_only=True):
        item = {headers[i]: clean(value) for i, value in enumerate(row) if i < len(headers) and headers[i]}
        if any(item.values()):
            rows.append(item)
    return rows


def load_records():
    records = []
    records.extend(load_underground())
    records.extend(load_danger())
    records.extend(load_waterlogging())
    records.extend(load_material())
    records.extend(load_teams())
    return records


def with_common(kind, name, address, lng, lat, attrs, contact_name="", contact_phone="", status="待核实", remark=""):
    attrs = {k: v for k, v in attrs.items() if v not in ("", None)}
    attrs["区域"] = REGION
    return {
        "kind": kind,
        "name": name,
        "unit_type": UNIT_TYPE_BY_KIND[kind],
        "layer_name": LAYER_BY_KIND[kind],
        "source_name": SOURCE_BY_KIND[kind],
        "address": address,
        "longitude": lng,
        "latitude": lat,
        "coordinate_status": "已定位" if lng is not None and lat is not None else "待补充",
        "contact_name": contact_name,
        "contact_phone": contact_phone,
        "status": status,
        "audit_status": "待审核",
        "attributes": attrs,
        "remark": remark,
    }


def load_underground():
    wb = openpyxl.load_workbook(FILES["underground"], data_only=True, read_only=True)
    output = []
    previous_name = ""
    for row in rows_from_sheet(wb["南关区"], 3):
        if not any(row.values()):
            continue
        base_name = row.get("名字") or previous_name
        if not base_name:
            base_name = row.get("地址") or row.get("行政区") or f"地下空间{len(output) + 1}"
        if row.get("名字"):
            previous_name = row["名字"]
        name_parts = [base_name]
        if not row.get("名字"):
            for key in ("类型", "行政区", "地址"):
                if row.get(key) and row[key] not in name_parts:
                    name_parts.append(row[key])
        name = "-".join(name_parts)
        attrs = dict(row)
        output.append(with_common(
            "underground",
            name,
            row.get("地址", ""),
            as_float(row.get("经度")),
            as_float(row.get("纬度")),
            attrs,
            contact_name=row.get("现场责任人") or row.get("产权单位责任人", ""),
            contact_phone=row.get("现场责任人联系方式") or row.get("产权单位责任人联系方式", ""),
            status=row.get("类型", "待核实"),
        ))
    return output


def load_danger():
    wb = openpyxl.load_workbook(FILES["danger"], data_only=True, read_only=True)
    output = []
    for row in rows_from_sheet(wb.active, 2):
        if not row.get("序号") or not row.get("镇街、村屯具体地址"):
            continue
        row["经度"] = coordinate_text(row.get("经度"))
        row["纬度"] = coordinate_text(row.get("纬度"))
        address = row.get("镇街、村屯具体地址", "")
        owner = row.get("产权人", "")
        name = f"{address}危房" if not owner else f"{owner}-{address}"
        output.append(with_common(
            "danger",
            name,
            address,
            as_float(row.get("经度")),
            as_float(row.get("纬度")),
            dict(row),
            contact_name=owner,
            contact_phone=row.get("产权人联系方式", ""),
            status=row.get("危险等级", "待核实"),
        ))
    return output


def load_waterlogging():
    wb = openpyxl.load_workbook(FILES["waterlogging"], data_only=True, read_only=True)
    output = []
    for row in rows_from_sheet(wb["城区易积水点"], 2):
        if not row.get("序号") or not row.get("前置点位"):
            continue
        output.append(with_common(
            "waterlogging",
            row["前置点位"],
            row["前置点位"],
            as_float(row.get("经度")),
            as_float(row.get("纬度")),
            dict(row),
            contact_name=row.get("包保人", ""),
            contact_phone="",
            status="待核实",
        ))
    return output


def load_material():
    wb = openpyxl.load_workbook(FILES["material"], data_only=True, read_only=True)
    output = []
    for ws in wb.worksheets:
        warehouse_name = clean(ws.cell(row=3, column=4).value) or ws.title
        materials = []
        for col in range(4, ws.max_column + 1):
            material = clean(ws.cell(row=4, column=col).value)
            quantity = clean(ws.cell(row=5, column=col).value)
            if material and quantity not in ("", "0"):
                materials.append({"物资名称": material, "数量": quantity})
        if not materials:
            continue
        attrs = {
            "工作表": ws.title,
            "仓库名称": warehouse_name,
            "物资明细": materials,
            "物资种类数": len(materials),
        }
        output.append(with_common(
            "material",
            warehouse_name,
            warehouse_name,
            None,
            None,
            attrs,
            status="库存信息已导入",
        ))
    return output


def load_teams():
    wb = openpyxl.load_workbook(FILES["team"], data_only=True, read_only=True)
    output = []
    ws = wb["队伍"]
    headers = ["序号", "所属县区", "队伍名称", "队伍类别", "地址", "负责人", "负责人电话", "联络人", "联络人电话", "人数", "经度", "纬度"]
    for values in ws.iter_rows(min_row=4, values_only=True):
        row = {headers[i]: clean(value) for i, value in enumerate(values) if i < len(headers)}
        if not row.get("序号") or not row.get("队伍名称"):
            continue
        output.append(with_common(
            "team",
            row["队伍名称"],
            row.get("地址", ""),
            as_float(row.get("经度")),
            as_float(row.get("纬度")),
            row,
            contact_name=row.get("联络人") or row.get("负责人", ""),
            contact_phone=row.get("联络人电话") or row.get("负责人电话", ""),
            status=row.get("队伍类别", "待核实"),
        ))
    return output


def ensure_department(conn):
    row = conn.execute("SELECT id FROM departments WHERE name = ?", ("南关区",)).fetchone()
    if row:
        conn.execute("UPDATE departments SET region = ? WHERE id = ?", (REGION, row[0]))
        return row[0]
    conn.execute("INSERT INTO departments(name, duty, region, created_at) VALUES(?, ?, ?, ?)", ("南关区", "南关区点位数据", REGION, int(time.time())))
    return conn.execute("SELECT id FROM departments WHERE name = ?", ("南关区",)).fetchone()[0]


def insert_specialized(conn, unit_id, record):
    now = int(time.time())
    attrs = record["attributes"]
    kind = record["kind"]
    table = SPECIALIZED_TABLE_BY_KIND[kind]
    payloads = {
        "underground": {
            "space_name": record["name"], "address": record["address"], "longitude": record["longitude"], "latitude": record["latitude"],
            "management_unit": attrs.get("行管部门") or attrs.get("产权单位"), "manager_name": attrs.get("现场责任人"), "contact_phone": attrs.get("现场责任人联系方式"),
            "risk_level": attrs.get("类型"), "data_status": record["status"], "remark": record["remark"],
        },
        "danger": {
            "house_name": record["name"], "address": record["address"], "longitude": record["longitude"], "latitude": record["latitude"],
            "danger_level": attrs.get("危险等级"), "structure_type": attrs.get("结构形式"), "hazard_description": attrs.get("建设年代"),
            "responsible_unit": attrs.get("镇街"), "contact_name": record["contact_name"], "contact_phone": record["contact_phone"], "data_status": record["status"], "remark": record["remark"],
        },
        "waterlogging": {
            "point_name": record["name"], "address": record["address"], "longitude": record["longitude"], "latitude": record["latitude"],
            "waterlogging_type": attrs.get("设备型号"), "responsible_unit": "南关区城管部门", "contact_name": record["contact_name"],
            "contact_phone": record["contact_phone"], "data_status": record["status"], "remark": record["remark"],
        },
        "material": {
            "warehouse_name": record["name"], "warehouse_address": record["address"], "longitude": record["longitude"], "latitude": record["latitude"],
            "inventory_status": record["status"], "remark": json.dumps(attrs.get("物资明细", []), ensure_ascii=False),
        },
        "team": {
            "team_name": record["name"], "contact_name": record["contact_name"], "contact_phone": record["contact_phone"],
            "station_address": record["address"], "longitude": record["longitude"], "latitude": record["latitude"], "service_area": REGION,
            "response_capability": attrs.get("人数"), "responsible_unit": attrs.get("所属县区"), "data_status": record["status"], "remark": record["remark"],
        },
    }
    payload = {k: v for k, v in payloads[kind].items() if v not in ("", None)}
    columns = ["unit_id"] + list(payload) + ["created_at", "updated_at"]
    placeholders = ",".join("?" for _ in columns)
    conn.execute(
        f"INSERT INTO {table}({','.join(columns)}) VALUES({placeholders})",
        [unit_id, *payload.values(), now, now],
    )


def import_db(db_path, records):
    conn = sqlite3.connect(db_path)
    try:
        now = int(time.time())
        department_columns = {row[1] for row in conn.execute("PRAGMA table_info(departments)")}
        if "region" not in department_columns:
            conn.execute("ALTER TABLE departments ADD COLUMN region TEXT")
            conn.execute("UPDATE departments SET region = '净月' WHERE region IS NULL OR region = ''")
        dept_id = ensure_department(conn)
        source_names = sorted({record["source_name"] for record in records})
        for source in source_names:
            conn.execute("DELETE FROM units WHERE source_name = ?", (source,))
        admin = conn.execute("SELECT id FROM users WHERE username = 'admin'").fetchone()
        admin_id = admin[0] if admin else None

        layer_ids = {row[1]: row[0] for row in conn.execute("SELECT id, name FROM layers")}
        counts = {source: 0 for source in source_names}
        located = {source: 0 for source in source_names}
        for record in records:
            cursor = conn.execute(
                """
                INSERT INTO units(
                    name, unit_type, layer_id, address, longitude, latitude, coordinate_status,
                    responsible_department_id, contact_name, contact_phone, status, audit_status,
                    attributes_json, remark, source_name, created_by, updated_by, created_at, updated_at
                )
                VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record["name"], record["unit_type"], layer_ids[record["layer_name"]], record["address"],
                    record["longitude"], record["latitude"], record["coordinate_status"], dept_id,
                    record["contact_name"], record["contact_phone"], record["status"], record["audit_status"],
                    json.dumps(record["attributes"], ensure_ascii=False), record["remark"], record["source_name"],
                    admin_id, admin_id, now, now,
                ),
            )
            insert_specialized(conn, cursor.lastrowid, record)
            counts[record["source_name"]] += 1
            if record["coordinate_status"] == "已定位":
                located[record["source_name"]] += 1

        for source in source_names:
            sample = next(record for record in records if record["source_name"] == source)
            path = str(FILES[sample["kind"]])
            existing = conn.execute("SELECT id FROM source_tables WHERE name = ?", (source,)).fetchone()
            values = (sample["layer_name"], "", path, "已导入", counts[source], counts[source] - located[source], now, source)
            if existing:
                conn.execute(
                    "UPDATE source_tables SET layer_name=?, expected_keywords=?, file_path=?, status=?, imported_rows=?, issue_count=?, updated_at=? WHERE name=?",
                    values,
                )
            else:
                conn.execute(
                    "INSERT INTO source_tables(layer_name, expected_keywords, file_path, status, imported_rows, issue_count, updated_at, name) VALUES(?, ?, ?, ?, ?, ?, ?, ?)",
                    values,
                )
        conn.commit()
        return counts, located
    finally:
        conn.close()


def main():
    records = load_records()
    print(json.dumps({"loaded": len(records), "by_source": {s: sum(1 for r in records if r["source_name"] == s) for s in SOURCE_BY_KIND.values()}}, ensure_ascii=False, indent=2))
    for db_path in DB_PATHS:
        counts, located = import_db(db_path, records)
        print(json.dumps({"db": str(db_path), "imported": counts, "located": located}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
