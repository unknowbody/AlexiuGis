from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import base64
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "database" / "alexiugis.db"
STATIC_DIR = BASE_DIR / "static"
ADMIN_DIST_DIR = BASE_DIR / "AlexiuAdmin" / "dist-local"
PORTAL_DIR = BASE_DIR / "AlexiuPortal"
SESSION_SECRET = os.environ.get("ALEXIUGIS_SECRET", "alexiugis-local-dev-secret").encode("utf-8")
SESSION_MAX_AGE = 8 * 60 * 60
WEATHER_CITY = os.environ.get("ALEXIUGIS_WEATHER_CITY", "Changchun")
WEATHER_DISPLAY_CITY = os.environ.get("ALEXIUGIS_WEATHER_DISPLAY_CITY", "\u957f\u6625")
REGION_JINGYUE = "\u51c0\u6708"
REGION_NANGUAN = "\u5357\u5173"
SYSTEM_ADMIN_ROLE = "\u7cfb\u7edf\u7ba1\u7406\u5458"
SOUTH_DEPARTMENTS = [
    ("\u5357\u5173\u5e94\u6025\u7ba1\u7406\u90e8\u95e8", "\u5357\u5173\u533a\u9632\u6c5b\u3001\u6551\u63f4\u961f\u4f0d\u3001\u4e8b\u4ef6\u8c03\u5ea6"),
    ("\u5357\u5173\u4f4f\u5efa\u90e8\u95e8", "\u5357\u5173\u533a\u5371\u623f\u3001\u5730\u4e0b\u7a7a\u95f4\u3001\u65bd\u5de5\u5de5\u5730"),
    ("\u5357\u5173\u57ce\u7ba1\u90e8\u95e8", "\u5357\u5173\u533a\u6613\u79ef\u6c34\u70b9\u4f4d\u3001\u9053\u8def\u5c01\u63a7"),
    ("\u5357\u5173\u6c11\u653f/\u8857\u9053", "\u5357\u5173\u533a\u907f\u96be\u573a\u6240\u548c\u8f6c\u79fb\u5b89\u7f6e"),
    ("\u5357\u5173\u7269\u8d44\u7ba1\u7406\u5355\u4f4d", "\u5357\u5173\u533a\u5e94\u6025\u4ed3\u5e93\u548c\u7269\u8d44\u8c03\u62e8"),
]


SPECIALIZED_TABLES = {
    "防汛抢险救援队伍": {
        "table": "flood_rescue_teams",
        "label": "防汛抢险救援队伍",
        "fields": [
            ("team_name", "队伍名称", "TEXT"),
            ("contact_name", "联系人", "TEXT"),
            ("contact_phone", "联系电话", "TEXT"),
            ("station_address", "驻点地址", "TEXT"),
            ("longitude", "经度", "REAL"),
            ("latitude", "纬度", "REAL"),
            ("service_area", "服务范围", "TEXT"),
            ("response_capability", "响应能力", "TEXT"),
            ("responsible_unit", "责任单位", "TEXT"),
            ("data_status", "数据状态", "TEXT"),
            ("remark", "备注", "TEXT"),
        ],
    },
    "应急避难场所": {
        "table": "emergency_shelters",
        "label": "应急避难场所",
        "fields": [
            ("shelter_name", "场所名称", "TEXT"),
            ("address", "地址", "TEXT"),
            ("longitude", "经度", "REAL"),
            ("latitude", "纬度", "REAL"),
            ("capacity", "容纳人数", "INTEGER"),
            ("management_unit", "管理单位", "TEXT"),
            ("contact_name", "联系人", "TEXT"),
            ("contact_phone", "联系电话", "TEXT"),
            ("open_status", "开放状态", "TEXT"),
            ("data_status", "数据状态", "TEXT"),
            ("remark", "备注", "TEXT"),
        ],
    },
    "应急物资仓库": {
        "table": "emergency_material_warehouses",
        "label": "应急物资仓库",
        "fields": [
            ("warehouse_name", "仓库名称", "TEXT"),
            ("material_name", "物资名称", "TEXT"),
            ("specification", "规格型号", "TEXT"),
            ("quantity", "数量", "REAL"),
            ("unit", "单位", "TEXT"),
            ("inbound_time", "入库时间", "TEXT"),
            ("outbound_time", "出库时间", "TEXT"),
            ("warehouse_address", "仓库地址", "TEXT"),
            ("longitude", "经度", "REAL"),
            ("latitude", "纬度", "REAL"),
            ("operator_name", "经办人", "TEXT"),
            ("contact_phone", "联系电话", "TEXT"),
            ("inventory_status", "库存状态", "TEXT"),
            ("remark", "备注", "TEXT"),
        ],
    },
    "地下空间": {
        "table": "underground_spaces",
        "label": "地下空间",
        "fields": [
            ("space_name", "地下空间名称", "TEXT"),
            ("address", "地址", "TEXT"),
            ("longitude", "经度", "REAL"),
            ("latitude", "纬度", "REAL"),
            ("entrance_count", "出入口数量", "INTEGER"),
            ("management_unit", "管理单位", "TEXT"),
            ("manager_name", "负责人", "TEXT"),
            ("contact_phone", "联系电话", "TEXT"),
            ("risk_level", "风险等级", "TEXT"),
            ("data_status", "数据状态", "TEXT"),
            ("remark", "备注", "TEXT"),
        ],
    },
    "易积水点位": {
        "table": "waterlogging_points",
        "label": "易积水点位",
        "fields": [
            ("point_name", "点位名称", "TEXT"),
            ("address", "地址", "TEXT"),
            ("longitude", "经度", "REAL"),
            ("latitude", "纬度", "REAL"),
            ("waterlogging_level", "易涝等级", "TEXT"),
            ("waterlogging_type", "积水类型", "TEXT"),
            ("responsible_unit", "责任单位", "TEXT"),
            ("contact_name", "联系人", "TEXT"),
            ("contact_phone", "联系电话", "TEXT"),
            ("data_status", "数据状态", "TEXT"),
            ("remark", "备注", "TEXT"),
        ],
    },
    "危房隐患": {
        "table": "dangerous_houses",
        "label": "危房隐患",
        "fields": [
            ("house_name", "危房名称", "TEXT"),
            ("address", "地址", "TEXT"),
            ("longitude", "经度", "REAL"),
            ("latitude", "纬度", "REAL"),
            ("danger_level", "危险等级", "TEXT"),
            ("structure_type", "结构类型", "TEXT"),
            ("hazard_description", "隐患描述", "TEXT"),
            ("responsible_unit", "责任单位", "TEXT"),
            ("contact_name", "联系人", "TEXT"),
            ("contact_phone", "联系电话", "TEXT"),
            ("data_status", "数据状态", "TEXT"),
            ("remark", "备注", "TEXT"),
        ],
    },
    "重点单位": {
        "table": "key_units",
        "label": "重点单位",
        "fields": [
            ("unit_name", "单位名称", "TEXT"),
            ("unit_category", "单位类别", "TEXT"),
            ("address", "地址", "TEXT"),
            ("longitude", "经度", "REAL"),
            ("latitude", "纬度", "REAL"),
            ("risk_level", "风险等级", "TEXT"),
            ("population", "人员规模", "INTEGER"),
            ("responsible_unit", "责任单位", "TEXT"),
            ("contact_name", "联系人", "TEXT"),
            ("contact_phone", "联系电话", "TEXT"),
            ("data_status", "数据状态", "TEXT"),
            ("remark", "备注", "TEXT"),
        ],
    },
    "视频监控点位": {
        "table": "video_monitoring_points",
        "label": "视频监控点位",
        "fields": [
            ("camera_name", "点位名称", "TEXT"),
            ("camera_code", "设备编号", "TEXT"),
            ("address", "地址", "TEXT"),
            ("longitude", "经度", "REAL"),
            ("latitude", "纬度", "REAL"),
            ("access_url", "接入地址", "TEXT"),
            ("platform_name", "所属平台", "TEXT"),
            ("online_status", "在线状态", "TEXT"),
            ("permission_level", "权限等级", "TEXT"),
            ("management_unit", "管理单位", "TEXT"),
            ("contact_name", "联系人", "TEXT"),
            ("contact_phone", "联系电话", "TEXT"),
            ("remark", "备注", "TEXT"),
        ],
    },
}
EXPECTED_SOURCE_TABLES = [
    ("\u9632\u6c5b\u62a2\u9669\u6551\u63f4\u961f\u4f0d\u8c03\u5ea6\u8054\u7cfb\u5361", "\u9632\u6c5b\u62a2\u9669\u6551\u63f4\u961f\u4f0d", "\u9632\u6c5b,\u62a2\u9669,\u6551\u63f4\u961f\u4f0d,\u8c03\u5ea6\u8054\u7cfb\u5361"),
    ("\u51c0\u6708\u533a\u5e94\u6025\u907f\u96be\u573a\u6240\u7edf\u8ba1\u8868", "\u5e94\u6025\u907f\u96be\u573a\u6240", "\u907f\u96be\u573a\u6240,\u7edf\u8ba1\u8868"),
    ("\u5e94\u6025\u7269\u8d44\u4ed3\u5e93/\u7269\u8d44\u51fa\u5165\u5e93\u767b\u8bb0\u8868", "\u5e94\u6025\u7269\u8d44\u4ed3\u5e93", "\u7269\u8d44,\u4ed3\u5e93,\u51fa\u5165\u5e93"),
    ("\u5730\u4e0b\u7a7a\u95f4\uff08\u51c0\u6708\u533a202\u5904\uff09", "\u5730\u4e0b\u7a7a\u95f4", "\u5730\u4e0b\u7a7a\u95f4"),
    ("\u5730\u4e0b\u7a7a\u95f4\u53ca\u6613\u79ef\u6c34\u70b9\u4f4d\u6e05\u5355", "\u6613\u79ef\u6c34\u70b9\u4f4d", "\u6613\u79ef\u6c34,\u79ef\u6c34\u70b9"),
    ("\u5371\u623f324", "\u5371\u623f\u9690\u60a3", "\u5371\u623f"),
    ("\u91cd\u70b9\u5355\u4f4d\u6e05\u5355", "\u91cd\u70b9\u5355\u4f4d", "\u91cd\u70b9\u5355\u4f4d"),
    ("\u89c6\u9891\u76d1\u63a7\u70b9\u4f4d\u6e05\u5355", "\u89c6\u9891\u76d1\u63a7\u70b9\u4f4d", "\u89c6\u9891,\u76d1\u63a7"),
]


def connect_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def now_ts():
    return int(time.time())


def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120000)
    return salt, base64.b64encode(digest).decode("ascii")


def verify_password(password, salt, password_hash):
    _, candidate = hash_password(password, salt)
    return hmac.compare_digest(candidate, password_hash)


def dict_row(row):
    return dict(row) if row else None


def is_admin_role(role):
    return role == SYSTEM_ADMIN_ROLE


def json_value(value):
    if value is None or value == "":
        return None
    return value




def translate_weather_condition(value):
    text = (value or "").strip()
    normalized = text.lower()
    mapping = {
        "sunny": "\u6674",
        "clear": "\u6674",
        "partly cloudy": "\u591a\u4e91",
        "cloudy": "\u591a\u4e91",
        "overcast": "\u9634",
        "mist": "\u8584\u96fe",
        "fog": "\u96fe",
        "patchy rain nearby": "\u5c40\u90e8\u6709\u96e8",
        "light rain": "\u5c0f\u96e8",
        "moderate rain": "\u4e2d\u96e8",
        "heavy rain": "\u5927\u96e8",
        "thundery outbreaks possible": "\u96f7\u9635\u96e8",
        "patchy snow nearby": "\u5c40\u90e8\u6709\u96ea",
        "light snow": "\u5c0f\u96ea",
        "moderate snow": "\u4e2d\u96ea",
        "heavy snow": "\u5927\u96ea",
    }
    if normalized in mapping:
        return mapping[normalized]
    if "rain" in normalized:
        return "\u6709\u96e8"
    if "snow" in normalized:
        return "\u6709\u96ea"
    if "cloud" in normalized:
        return "\u591a\u4e91"
    if "fog" in normalized or "mist" in normalized:
        return "\u96fe"
    return text or "\u5b9e\u65f6\u5929\u6c14"



def create_specialized_tables(conn):
    for config in SPECIALIZED_TABLES.values():
        columns = [
            "id INTEGER PRIMARY KEY AUTOINCREMENT",
            "unit_id INTEGER NOT NULL UNIQUE",
        ]
        columns.extend(f"{name} {column_type}" for name, _, column_type in config["fields"])
        columns.extend([
            "created_at INTEGER NOT NULL",
            "updated_at INTEGER NOT NULL",
            "archived_at INTEGER",
            "FOREIGN KEY(unit_id) REFERENCES units(id) ON DELETE CASCADE",
        ])
        conn.execute(f"CREATE TABLE IF NOT EXISTS {config['table']} ({', '.join(columns)})")
        conn.execute(f"CREATE INDEX IF NOT EXISTS idx_{config['table']}_unit_id ON {config['table']}(unit_id)")
        conn.execute(f"CREATE INDEX IF NOT EXISTS idx_{config['table']}_archived_at ON {config['table']}(archived_at)")


def specialized_schema_for_frontend():
    return {
        layer_name: {
            "table": config["table"],
            "label": config["label"],
            "fields": [
                {"name": name, "label": label, "type": column_type}
                for name, label, column_type in config["fields"]
            ],
        }
        for layer_name, config in SPECIALIZED_TABLES.items()
    }


def layer_config_by_id(conn, layer_id):
    row = conn.execute("SELECT name FROM layers WHERE id = ?", (layer_id,)).fetchone()
    if not row:
        return None, None
    return row["name"], SPECIALIZED_TABLES.get(row["name"])


def unit_common_values(conn, unit_row):
    dept_name = ""
    if unit_row["responsible_department_id"]:
        dept = conn.execute("SELECT name FROM departments WHERE id = ?", (unit_row["responsible_department_id"],)).fetchone()
        dept_name = dept["name"] if dept else ""
    return {
        "name": unit_row["name"],
        "address": unit_row["address"],
        "longitude": unit_row["longitude"],
        "latitude": unit_row["latitude"],
        "contact_name": unit_row["contact_name"],
        "contact_phone": unit_row["contact_phone"],
        "responsible_unit": dept_name,
        "management_unit": dept_name,
        "data_status": unit_row["status"],
        "open_status": unit_row["status"],
        "inventory_status": unit_row["status"],
        "online_status": unit_row["status"],
        "remark": unit_row["remark"],
    }


def first_attr(attrs, labels):
    for label in labels:
        if label in attrs and attrs[label] not in (None, ""):
            return attrs[label]
    return None


def default_specialized_values(conn, layer_name, unit_row, attrs):
    common = unit_common_values(conn, unit_row)
    values = {}
    if layer_name == "防汛抢险救援队伍":
        values.update({
            "team_name": common["name"],
            "station_address": common["address"],
            "service_area": first_attr(attrs, ["服务范围"]),
            "response_capability": first_attr(attrs, ["响应能力"]),
        })
    elif layer_name == "应急避难场所":
        values.update({
            "shelter_name": common["name"],
            "capacity": first_attr(attrs, ["容纳人数", "容量"]),
        })
    elif layer_name == "应急物资仓库":
        values.update({
            "warehouse_name": common["name"],
            "warehouse_address": common["address"],
            "material_name": first_attr(attrs, ["物资名称", "物资类别"]),
            "specification": first_attr(attrs, ["规格型号", "规格"]),
            "quantity": first_attr(attrs, ["数量"]),
            "unit": first_attr(attrs, ["单位"]),
            "operator_name": first_attr(attrs, ["经办人"]),
        })
    elif layer_name == "地下空间":
        values.update({
            "space_name": common["name"],
            "entrance_count": first_attr(attrs, ["出入口数量"]),
            "risk_level": first_attr(attrs, ["风险等级"]),
        })
    elif layer_name == "易积水点位":
        values.update({
            "point_name": common["name"],
            "waterlogging_level": first_attr(attrs, ["易涝等级"]),
            "waterlogging_type": first_attr(attrs, ["积水类型"]),
        })
    elif layer_name == "危房隐患":
        values.update({
            "house_name": common["name"],
            "danger_level": first_attr(attrs, ["危险等级"]),
            "structure_type": first_attr(attrs, ["结构类型"]),
            "hazard_description": first_attr(attrs, ["隐患描述"]),
        })
    elif layer_name == "重点单位":
        values.update({
            "unit_name": common["name"],
            "unit_category": first_attr(attrs, ["单位类别", "分类标签"]),
            "risk_level": first_attr(attrs, ["风险等级"]),
            "population": first_attr(attrs, ["人员规模", "人数"]),
        })
    elif layer_name == "视频监控点位":
        values.update({
            "camera_name": common["name"],
            "camera_code": first_attr(attrs, ["设备编号", "点位编号"]),
            "access_url": first_attr(attrs, ["接入地址", "视频地址"]),
            "platform_name": first_attr(attrs, ["所属平台"]),
            "permission_level": first_attr(attrs, ["权限等级"]),
        })
    values.update({key: value for key, value in common.items() if key not in values})
    return values

def coerce_specialized_value(value, column_type):
    if value in (None, ""):
        return None
    if column_type == "INTEGER":
        try:
            return int(value)
        except (TypeError, ValueError):
            return None
    if column_type == "REAL":
        try:
            return float(value)
        except (TypeError, ValueError):
            return None
    return str(value)


def sync_specialized_unit(conn, unit_id, specialized=None):
    unit_row = conn.execute("SELECT * FROM units WHERE id = ?", (unit_id,)).fetchone()
    if not unit_row:
        return
    layer_name, config = layer_config_by_id(conn, unit_row["layer_id"])
    if not config:
        return
    attrs = json.loads(unit_row["attributes_json"] or "{}")
    defaults = default_specialized_values(conn, layer_name, unit_row, attrs)
    incoming = specialized or {}
    field_values = {}
    for name, _, column_type in config["fields"]:
        raw_value = incoming[name] if name in incoming else defaults.get(name)
        field_values[name] = coerce_specialized_value(raw_value, column_type)
    existing = conn.execute(f"SELECT id FROM {config['table']} WHERE unit_id = ?", (unit_id,)).fetchone()
    if existing:
        assignments = ", ".join(f"{name} = ?" for name in field_values)
        conn.execute(
            f"UPDATE {config['table']} SET {assignments}, updated_at = ?, archived_at = NULL WHERE unit_id = ?",
            tuple(field_values.values()) + (now_ts(), unit_id),
        )
    else:
        columns = ["unit_id"] + list(field_values.keys()) + ["created_at", "updated_at"]
        placeholders = ", ".join("?" for _ in columns)
        conn.execute(
            f"INSERT INTO {config['table']}({', '.join(columns)}) VALUES({placeholders})",
            (unit_id,) + tuple(field_values.values()) + (now_ts(), now_ts()),
        )


def archive_specialized_unit(conn, unit_id):
    for config in SPECIALIZED_TABLES.values():
        conn.execute(f"UPDATE {config['table']} SET archived_at = ?, updated_at = ? WHERE unit_id = ?", (now_ts(), now_ts(), unit_id))


def get_specialized_unit(conn, layer_name, unit_id):
    config = SPECIALIZED_TABLES.get(layer_name)
    if not config:
        return {}
    row = conn.execute(f"SELECT * FROM {config['table']} WHERE unit_id = ? AND archived_at IS NULL", (unit_id,)).fetchone()
    if not row:
        return {}
    item = dict_row(row)
    for meta_key in ["id", "unit_id", "created_at", "updated_at", "archived_at"]:
        item.pop(meta_key, None)
    return item


def ensure_column(conn, table_name, column_name, definition):
    columns = [row["name"] for row in conn.execute(f"PRAGMA table_info({table_name})")]
    if column_name not in columns:
        conn.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {definition}")


def backfill_specialized_tables(conn):
    for row in conn.execute("SELECT id FROM units WHERE archived_at IS NULL"):
        sync_specialized_unit(conn, row["id"])


def init_db():
    with connect_db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS departments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                duty TEXT DEFAULT '',
                created_at INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS roles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                description TEXT DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                display_name TEXT NOT NULL,
                department_id INTEGER,
                role_id INTEGER NOT NULL,
                phone TEXT DEFAULT '',
                salt TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at INTEGER NOT NULL,
                updated_at INTEGER NOT NULL,
                FOREIGN KEY(department_id) REFERENCES departments(id),
                FOREIGN KEY(role_id) REFERENCES roles(id)
            );

            CREATE TABLE IF NOT EXISTS layers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                group_name TEXT NOT NULL,
                geometry_type TEXT NOT NULL DEFAULT 'point',
                priority INTEGER NOT NULL DEFAULT 100,
                is_visible INTEGER NOT NULL DEFAULT 1,
                style_color TEXT NOT NULL DEFAULT '#1b7f6f',
                description TEXT DEFAULT '',
                created_at INTEGER NOT NULL,
                updated_at INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS units (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                unit_type TEXT NOT NULL,
                layer_id INTEGER NOT NULL,
                address TEXT DEFAULT '',
                longitude REAL,
                latitude REAL,
                coordinate_status TEXT NOT NULL DEFAULT '待补充',
                responsible_department_id INTEGER,
                contact_name TEXT DEFAULT '',
                contact_phone TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT '待核实',
                audit_status TEXT NOT NULL DEFAULT '待审核',
                attributes_json TEXT NOT NULL DEFAULT '{}',
                remark TEXT DEFAULT '',
                source_name TEXT DEFAULT '',
                created_by INTEGER,
                updated_by INTEGER,
                created_at INTEGER NOT NULL,
                updated_at INTEGER NOT NULL,
                archived_at INTEGER,
                FOREIGN KEY(layer_id) REFERENCES layers(id),
                FOREIGN KEY(responsible_department_id) REFERENCES departments(id),
                FOREIGN KEY(created_by) REFERENCES users(id),
                FOREIGN KEY(updated_by) REFERENCES users(id)
            );

            CREATE INDEX IF NOT EXISTS idx_units_type ON units(unit_type);
            CREATE INDEX IF NOT EXISTS idx_units_layer ON units(layer_id);
            CREATE INDEX IF NOT EXISTS idx_units_coordinate_status ON units(coordinate_status);
            CREATE INDEX IF NOT EXISTS idx_units_active ON units(archived_at);

            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                event_type TEXT NOT NULL,
                level TEXT NOT NULL DEFAULT '一般',
                address TEXT DEFAULT '',
                longitude REAL,
                latitude REAL,
                status TEXT NOT NULL DEFAULT '待处置',
                reported_at INTEGER NOT NULL,
                summary TEXT DEFAULT '',
                created_by INTEGER,
                updated_at INTEGER NOT NULL,
                FOREIGN KEY(created_by) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                action TEXT NOT NULL,
                target_type TEXT NOT NULL,
                target_id INTEGER,
                detail TEXT DEFAULT '',
                created_at INTEGER NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            );
            """
        )
        create_specialized_tables(conn)
        ensure_column(conn, "departments", "region", f"TEXT NOT NULL DEFAULT '{REGION_JINGYUE}'")
        conn.execute("UPDATE departments SET region = ? WHERE region IS NULL OR region = ''", (REGION_JINGYUE,))

        for role, desc in [
            ("系统管理员", "维护用户、角色、图层和全部数据"),
            ("数据维护员", "维护本部门点位台账和坐标信息"),
            ("指挥调度员", "查看态势、事件和调度信息"),
        ]:
            conn.execute("INSERT OR IGNORE INTO roles(name, description) VALUES(?, ?)", (role, desc))

        for name, duty in [
            ("应急管理部门", "防汛、救援队伍、事件调度"),
            ("住建部门", "危房、地下空间、施工工地"),
            ("城管部门", "易积水点位、道路封控"),
            ("民政/街道", "避难场所和转移安置"),
            ("物资管理单位", "应急仓库和物资调拨"),
        ]:
            conn.execute(
                "INSERT OR IGNORE INTO departments(name, duty, created_at) VALUES(?, ?, ?)",
                (name, duty, now_ts()),
            )
        conn.execute("UPDATE departments SET region = ? WHERE region IS NULL OR region = ''", (REGION_JINGYUE,))
        for name, duty in SOUTH_DEPARTMENTS:
            conn.execute(
                "INSERT OR IGNORE INTO departments(name, duty, region, created_at) VALUES(?, ?, ?, ?)",
                (name, duty, REGION_NANGUAN, now_ts()),
            )

        for name, group_name, priority, color, desc in [
            ("防汛抢险救援队伍", "应急资源层", 10, "#0f766e", "队伍驻点、联系人、响应能力"),
            ("应急避难场所", "应急资源层", 20, "#2563eb", "安置容量、开放状态、联系人"),
            ("应急物资仓库", "应急资源层", 30, "#7c3aed", "仓库位置、库存状态、调拨信息"),
            ("地下空间", "风险隐患层", 40, "#b45309", "地下空间风险等级和出入口信息"),
            ("易积水点位", "风险隐患层", 50, "#0284c7", "积水类型、预警和封控状态"),
            ("危房隐患", "风险隐患层", 60, "#dc2626", "危房等级、责任单位、治理状态"),
            ("重点单位", "风险隐患层", 70, "#ea580c", "学校、医院、商业体和企业等敏感目标"),
            ("视频监控点位", "动态感知层", 80, "#475569", "视频点位状态和权限分级"),
        ]:
            conn.execute(
                """
                INSERT OR IGNORE INTO layers(name, group_name, priority, style_color, description, created_at, updated_at)
                VALUES(?, ?, ?, ?, ?, ?, ?)
                """,
                (name, group_name, priority, color, desc, now_ts(), now_ts()),
            )

        conn.execute(
            """
            UPDATE units
            SET responsible_department_id = (SELECT id FROM departments WHERE name = '住建部门')
            WHERE layer_id = (SELECT id FROM layers WHERE name = '地下空间')
              AND archived_at IS NULL
              AND (source_name IS NULL OR source_name NOT LIKE '南关区%')
            """
        )

        admin_role = conn.execute("SELECT id FROM roles WHERE name = '系统管理员'").fetchone()["id"]
        maintainer_role = conn.execute("SELECT id FROM roles WHERE name = '数据维护员'").fetchone()["id"]
        emergency_dept = conn.execute("SELECT id FROM departments WHERE name = '应急管理部门'").fetchone()["id"]
        nanguan_emergency_dept = conn.execute("SELECT id FROM departments WHERE name = '南关应急管理部门'").fetchone()["id"]
        conn.execute(
            """
            UPDATE units
            SET responsible_department_id = ?
            WHERE responsible_department_id IS NULL
              AND archived_at IS NULL
            """,
            (emergency_dept,),
        )
        if not conn.execute("SELECT id FROM users WHERE username = 'admin'").fetchone():
            salt, password_hash = hash_password("admin12345")
            conn.execute(
                """
                INSERT INTO users(username, display_name, department_id, role_id, phone, salt, password_hash, created_at, updated_at)
                VALUES('admin', '系统管理员', ?, ?, '', ?, ?, ?, ?)
                """,
                (emergency_dept, admin_role, salt, password_hash, now_ts(), now_ts()),
            )
        seed_users = [
            ("User01", "User01", "User01@2026"),
            ("User02", "User02", "User02@2026"),
        ]
        for username, display_name, password in seed_users:
            if not conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone():
                salt, password_hash = hash_password(password)
                conn.execute(
                    """
                    INSERT INTO users(username, display_name, department_id, role_id, phone, salt, password_hash, created_at, updated_at)
                    VALUES(?, ?, ?, ?, '', ?, ?, ?, ?)
                    """,
                    (username, display_name, emergency_dept, admin_role, salt, password_hash, now_ts(), now_ts()),
                )
        conn.execute("UPDATE users SET department_id = ?, role_id = ?, updated_at = ? WHERE username = 'User01'", (emergency_dept, maintainer_role, now_ts()))
        conn.execute("UPDATE users SET department_id = ?, role_id = ?, updated_at = ? WHERE username = 'User02'", (nanguan_emergency_dept, maintainer_role, now_ts()))


        if conn.execute("SELECT COUNT(*) AS total FROM units").fetchone()["total"] == 0:
            admin_id = conn.execute("SELECT id FROM users WHERE username = 'admin'").fetchone()["id"]
            layer_ids = {row["name"]: row["id"] for row in conn.execute("SELECT id, name FROM layers")}
            dept_ids = {row["name"]: row["id"] for row in conn.execute("SELECT id, name FROM departments")}
            seed_units = [
                ("净月防汛抢险队伍一队", "救援队伍", "防汛抢险救援队伍", "净月高新区核心区", 125.4206, 43.7992, "已定位", "应急管理部门", "可用", {"响应能力": "30分钟内集结", "服务范围": "净月核心区"}),
                ("净月潭应急避难场所", "避难场所", "应急避难场所", "净月潭周边", 125.4601, 43.7908, "已定位", "民政/街道", "开放", {"容纳人数": 1200}),
                ("现代农业示范中心6号仓库", "物资仓库", "应急物资仓库", "现代农业示范中心", None, None, "待补充", "物资管理单位", "库存充足", {"物资类别": "防汛物资", "数据来源": "物资出入库登记表"}),
                ("地下空间样本点位", "地下空间", "地下空间", "净月区地下空间台账", None, None, "待补充", "住建部门", "重点关注", {"风险等级": "待核实", "出入口数量": "待补充"}),
                ("易积水样本点位", "易积水点", "易积水点位", "地下空间及易积水点位清单", None, None, "待补充", "城管部门", "预警", {"易涝等级": "待核实"}),
                ("危房324样本点位", "危房", "危房隐患", "危房324台账", None, None, "待补充", "住建部门", "待复核", {"危险等级": "待核实"}),
            ]
            for item in seed_units:
                name, unit_type, layer, address, lng, lat, coord_status, dept, status, attrs = item
                conn.execute(
                    """
                    INSERT INTO units(
                        name, unit_type, layer_id, address, longitude, latitude, coordinate_status,
                        responsible_department_id, status, audit_status, attributes_json, source_name,
                        created_by, updated_by, created_at, updated_at
                    )
                    VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, '待审核', ?, '一期启动资料', ?, ?, ?, ?)
                    """,
                    (
                        name,
                        unit_type,
                        layer_ids[layer],
                        address,
                        lng,
                        lat,
                        coord_status,
                        dept_ids[dept],
                        status,
                        json.dumps(attrs, ensure_ascii=False),
                        admin_id,
                        admin_id,
                        now_ts(),
                        now_ts(),
                    ),
                )

        backfill_specialized_tables(conn)


def sign_session(payload):
    raw = base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode("utf-8")).decode("ascii")
    signature = hmac.new(SESSION_SECRET, raw.encode("ascii"), hashlib.sha256).hexdigest()
    return f"{raw}.{signature}"


def read_session(cookie_header):
    if not cookie_header:
        return None
    cookies = {}
    for chunk in cookie_header.split(";"):
        if "=" in chunk:
            key, value = chunk.strip().split("=", 1)
            cookies[key] = value
    token = cookies.get("alexiugis_session")
    if not token or "." not in token:
        return None
    raw, signature = token.rsplit(".", 1)
    expected = hmac.new(SESSION_SECRET, raw.encode("ascii"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(signature, expected):
        return None
    try:
        payload = json.loads(base64.urlsafe_b64decode(raw.encode("ascii")).decode("utf-8"))
    except (ValueError, json.JSONDecodeError):
        return None
    if payload.get("exp", 0) < now_ts():
        return None
    return payload


class AppHandler(BaseHTTPRequestHandler):
    server_version = "AlexiuGIS/0.1"
    allowed_dev_origins = {"http://127.0.0.1:5173", "http://localhost:5173"}

    def send_cors_headers(self):
        origin = self.headers.get("Origin")
        if origin in self.allowed_dev_origins:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Access-Control-Allow-Credentials", "true")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
            self.send_header("Vary", "Origin")

    def do_OPTIONS(self):
        self.send_response(HTTPStatus.NO_CONTENT)
        self.send_cors_headers()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path in ("/login", "/login/"):
            return self.serve_file(STATIC_DIR / "index.html", "text/html; charset=utf-8")
        if parsed.path in ("/admin", "/admin/", "/admin-mobile", "/admin-mobile/"):
            return self.serve_file(ADMIN_DIST_DIR / "index.html", "text/html; charset=utf-8")
        if parsed.path == "/":
            if not self.current_user():
                return self.redirect_to_login()
            return self.serve_file(PORTAL_DIR / "index.html", "text/html; charset=utf-8")
        if parsed.path in ("/mobile", "/mobile/"):
            if not self.current_user():
                return self.redirect_to_login()
            return self.serve_file(PORTAL_DIR / "mobile.html", "text/html; charset=utf-8")
        if parsed.path in ("/portal", "/portal/"):
            return self.redirect_to("/")
        if parsed.path in ("/portal-mobile", "/portal-mobile/"):
            return self.redirect_to("/mobile")
        if parsed.path.startswith("/portal/"):
            relative_path = parsed.path.replace("/portal/", "", 1)
            file_path = PORTAL_DIR / relative_path
            content_type = "text/plain; charset=utf-8"
            if file_path.suffix == ".css":
                content_type = "text/css; charset=utf-8"
            elif file_path.suffix == ".js":
                content_type = "application/javascript; charset=utf-8"
            elif file_path.suffix == ".html":
                content_type = "text/html; charset=utf-8"
            elif file_path.suffix == ".woff2":
                content_type = "font/woff2"
            elif file_path.suffix == ".woff":
                content_type = "font/woff"
            elif file_path.suffix in (".ttf", ".otf"):
                content_type = "font/ttf"
            elif file_path.suffix == ".eot":
                content_type = "application/vnd.ms-fontobject"
            elif file_path.suffix == ".svg":
                content_type = "image/svg+xml"
            return self.serve_file(file_path, content_type)
        if parsed.path.startswith("/assets/"):
            file_path = ADMIN_DIST_DIR / parsed.path.lstrip("/")
            content_type = "application/octet-stream"
            if file_path.suffix == ".css":
                content_type = "text/css; charset=utf-8"
            elif file_path.suffix == ".js":
                content_type = "application/javascript; charset=utf-8"
            elif file_path.suffix == ".woff2":
                content_type = "font/woff2"
            elif file_path.suffix == ".woff":
                content_type = "font/woff"
            elif file_path.suffix in (".ttf", ".otf"):
                content_type = "font/ttf"
            elif file_path.suffix == ".eot":
                content_type = "application/vnd.ms-fontobject"
            elif file_path.suffix == ".svg":
                content_type = "image/svg+xml"
            return self.serve_file(file_path, content_type)
        if parsed.path == "/data-management":
            return self.serve_file(STATIC_DIR / "index.html", "text/html; charset=utf-8")
        if parsed.path.startswith("/static/"):
            file_path = STATIC_DIR / parsed.path.replace("/static/", "", 1)
            content_type = "text/plain"
            if file_path.suffix == ".css":
                content_type = "text/css; charset=utf-8"
            elif file_path.suffix == ".js":
                content_type = "application/javascript; charset=utf-8"
            return self.serve_file(file_path, content_type)
        if parsed.path.startswith("/api/"):
            return self.handle_api("GET", parsed.path, parse_qs(parsed.query))
        self.not_found()

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/"):
            return self.handle_api("POST", parsed.path, parse_qs(parsed.query))
        self.not_found()

    def do_PUT(self):
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/"):
            return self.handle_api("PUT", parsed.path, parse_qs(parsed.query))
        self.not_found()

    def do_DELETE(self):
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/"):
            return self.handle_api("DELETE", parsed.path, parse_qs(parsed.query))
        self.not_found()

    def serve_file(self, file_path, content_type):
        if not file_path.exists() or not file_path.is_file():
            return self.not_found()
        data = file_path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_cors_headers()
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def redirect_to_login(self):
        return self.redirect_to("/login")

    def redirect_to(self, location):
        self.send_response(HTTPStatus.FOUND)
        self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def json_response(self, payload, status=HTTPStatus.OK, headers=None):
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_cors_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(data)

    def not_found(self):
        self.json_response({"error": "未找到请求资源"}, HTTPStatus.NOT_FOUND)

    def read_json(self):
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length == 0:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def current_user(self):
        session = read_session(self.headers.get("Cookie"))
        if not session:
            return None
        with connect_db() as conn:
            row = conn.execute(
                """
                SELECT u.id, u.username, u.display_name, u.phone, u.department_id, u.is_active,
                       d.name AS department, d.region AS department_region, r.name AS role
                FROM users u
                LEFT JOIN departments d ON d.id = u.department_id
                JOIN roles r ON r.id = u.role_id
                WHERE u.id = ?
                """,
                (session.get("uid"),),
            ).fetchone()
            if not row or row["is_active"] != 1:
                return None
            return dict_row(row)

    def require_user(self):
        user = self.current_user()
        if not user:
            self.json_response({"error": "请先登录"}, HTTPStatus.UNAUTHORIZED)
            return None
        return user

    def require_admin(self, user):
        if not is_admin_role(user["role"]):
            self.json_response({"error": "需要系统管理员权限"}, HTTPStatus.FORBIDDEN)
            return False
        return True

    def audit(self, conn, user_id, action, target_type, target_id=None, detail=""):
        conn.execute(
            "INSERT INTO audit_logs(user_id, action, target_type, target_id, detail, created_at) VALUES(?, ?, ?, ?, ?, ?)",
            (user_id, action, target_type, target_id, detail, now_ts()),
        )

    def handle_api(self, method, path, query):
        try:
            if path == "/api/login" and method == "POST":
                return self.login()
            if path == "/api/logout" and method == "POST":
                return self.json_response(
                    {"ok": True},
                    headers={"Set-Cookie": "alexiugis_session=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax"},
                )

            # Weather remains public; resource APIs require login so map data is scoped by user region.
            if path == "/api/weather" and method == "GET":
                return self.weather()

            user = self.require_user()
            if not user:
                return

            if path == "/api/me" and method == "GET":
                return self.json_response({"user": user})
            if path == "/api/bootstrap" and method == "GET":
                return self.bootstrap(user)
            if path == "/api/summary" and method == "GET":
                return self.summary(user)
            if path == "/api/layers" and method == "GET":
                return self.layers()
            if path == "/api/units" and method == "GET":
                return self.units(query, user)
            if path == "/api/units" and method == "POST":
                return self.create_unit(user)
            if path.startswith("/api/units/") and method == "PUT":
                return self.update_unit(user, int(path.rsplit("/", 1)[1]))
            if path.startswith("/api/units/") and method == "DELETE":
                return self.archive_unit(user, int(path.rsplit("/", 1)[1]))
            if path == "/api/users" and method == "GET":
                if not self.require_admin(user):
                    return
                return self.users()
            if path == "/api/users" and method == "POST":
                if not self.require_admin(user):
                    return
                return self.create_user(user)
            if path.startswith("/api/users/") and method == "PUT":
                if not self.require_admin(user):
                    return
                return self.update_user(user, int(path.rsplit("/", 1)[1]))
            if path == "/api/departments" and method == "GET":
                if not self.require_admin(user):
                    return
                return self.departments()
            if path == "/api/departments" and method == "POST":
                if not self.require_admin(user):
                    return
                return self.create_department(user)
            if path.startswith("/api/departments/") and method == "PUT":
                if not self.require_admin(user):
                    return
                return self.update_department(user, int(path.rsplit("/", 1)[1]))
            if path.startswith("/api/departments/") and method == "DELETE":
                if not self.require_admin(user):
                    return
                return self.delete_department(user, int(path.rsplit("/", 1)[1]))
            if path == "/api/import-issues" and method == "GET":
                return self.import_issues()
            if path == "/api/audit" and method == "GET":
                return self.audit_logs()
            self.not_found()
        except json.JSONDecodeError:
            self.json_response({"error": "JSON 格式不正确"}, HTTPStatus.BAD_REQUEST)
        except sqlite3.IntegrityError as exc:
            self.json_response({"error": f"数据约束失败：{exc}"}, HTTPStatus.BAD_REQUEST)
        except ValueError:
            self.json_response({"error": "请求参数不正确"}, HTTPStatus.BAD_REQUEST)

    def login(self):
        body = self.read_json()
        username = (body.get("username") or "").strip()
        password = body.get("password") or ""
        with connect_db() as conn:
            row = conn.execute(
                """
                SELECT u.*, r.name AS role, d.name AS department, d.region AS department_region
                FROM users u
                JOIN roles r ON r.id = u.role_id
                LEFT JOIN departments d ON d.id = u.department_id
                WHERE u.username = ? AND u.is_active = 1
                """,
                (username,),
            ).fetchone()
            if not row or not verify_password(password, row["salt"], row["password_hash"]):
                return self.json_response({"error": "用户名或密码不正确"}, HTTPStatus.UNAUTHORIZED)
            token = sign_session({"uid": row["id"], "exp": now_ts() + SESSION_MAX_AGE})
            self.audit(conn, row["id"], "登录", "user", row["id"], "用户登录后台")
            return self.json_response(
                {
                    "user": {
                        "id": row["id"],
                        "username": row["username"],
                        "display_name": row["display_name"],
                        "department_id": row["department_id"],
                        "department": row["department"],
                        "department_region": row["department_region"],
                        "role": row["role"],
                    }
                },
                headers={"Set-Cookie": f"alexiugis_session={token}; Path=/; Max-Age={SESSION_MAX_AGE}; HttpOnly; SameSite=Lax"},
            )

    def bootstrap(self, user):
        with connect_db() as conn:
            return self.json_response(
                {
                    "user": user,
                    "roles": [dict_row(row) for row in conn.execute("SELECT id, name, description FROM roles ORDER BY id")],
                    "departments": [dict_row(row) for row in conn.execute("SELECT id, name, duty, region FROM departments ORDER BY region, id")],
                    "layers": [dict_row(row) for row in conn.execute("SELECT * FROM layers ORDER BY priority, id")],
                    "specializedTables": specialized_schema_for_frontend(),
                }
            )

    def summary(self, user=None):
        with connect_db() as conn:
            scope_sql, scope_params = self.unit_scope_clause(user, "units")
            totals = dict_row(
                conn.execute(
                    f"""
                    SELECT
                        COUNT(*) AS total_units,
                        SUM(CASE WHEN longitude IS NOT NULL AND latitude IS NOT NULL THEN 1 ELSE 0 END) AS located_units,
                        SUM(CASE WHEN longitude IS NULL OR latitude IS NULL THEN 1 ELSE 0 END) AS missing_coordinates,
                        SUM(CASE WHEN audit_status = '待审核' THEN 1 ELSE 0 END) AS pending_audit
                    FROM units
                    WHERE archived_at IS NULL {scope_sql}
                    """,
                    scope_params,
                ).fetchone()
            )
            scope_sql, scope_params = self.unit_scope_clause(user, "u")
            by_layer = [
                dict_row(row)
                for row in conn.execute(
                    f"""
                    SELECT l.name, l.style_color, COUNT(u.id) AS total
                    FROM layers l
                    LEFT JOIN units u ON u.layer_id = l.id AND u.archived_at IS NULL {scope_sql}
                    GROUP BY l.id
                    ORDER BY l.priority
                    """,
                    scope_params,
                )
            ]
            return self.json_response({"totals": totals, "by_layer": by_layer})

    def layers(self):
        with connect_db() as conn:
            rows = conn.execute("SELECT * FROM layers ORDER BY priority, id").fetchall()
            return self.json_response({"layers": [dict_row(row) for row in rows]})

    def unit_scope_clause(self, user, unit_alias="u"):
        if not user or is_admin_role(user["role"]):
            return "", []
        region = user.get("department_region")
        if not region:
            return " AND 1 = 0", []
        alias = f"{unit_alias}." if unit_alias else ""
        return (
            f" AND EXISTS (SELECT 1 FROM departments scope_d WHERE scope_d.id = {alias}responsible_department_id AND scope_d.region = ?)",
            [region],
        )

    def unit_in_user_region(self, conn, user, unit_id):
        if is_admin_role(user["role"]):
            return True
        region = user.get("department_region")
        if not region:
            return False
        row = conn.execute(
            """
            SELECT 1
            FROM units u
            JOIN departments d ON d.id = u.responsible_department_id
            WHERE u.id = ? AND u.archived_at IS NULL AND d.region = ?
            """,
            (unit_id, region),
        ).fetchone()
        return bool(row)

    def department_in_user_region(self, conn, user, department_id):
        if not department_id:
            return False
        if is_admin_role(user["role"]):
            return True
        region = user.get("department_region")
        if not region:
            return False
        row = conn.execute("SELECT 1 FROM departments WHERE id = ? AND region = ?", (department_id, region)).fetchone()
        return bool(row)

    def units(self, query, user=None):
        layer = (query.get("layer", [""])[0] or "").strip()
        keyword = (query.get("keyword", [""])[0] or "").strip()
        coordinate_status = (query.get("coordinate_status", [""])[0] or "").strip()
        clauses = ["u.archived_at IS NULL"]
        params = []
        if layer:
            clauses.append("u.layer_id = ?")
            params.append(layer)
        if keyword:
            clauses.append("(u.name LIKE ? OR u.address LIKE ? OR u.contact_name LIKE ?)")
            params.extend([f"%{keyword}%", f"%{keyword}%", f"%{keyword}%"])
        if coordinate_status:
            clauses.append("u.coordinate_status = ?")
            params.append(coordinate_status)
        scope_sql, scope_params = self.unit_scope_clause(user, "u")
        if scope_sql:
            clauses.append(scope_sql.replace(" AND ", "", 1))
            params.extend(scope_params)
        sql = f"""
            SELECT u.*, l.name AS layer_name, l.style_color, d.name AS responsible_department
            FROM units u
            JOIN layers l ON l.id = u.layer_id
            LEFT JOIN departments d ON d.id = u.responsible_department_id
            WHERE {' AND '.join(clauses)}
            ORDER BY u.updated_at DESC, u.id DESC
        """
        with connect_db() as conn:
            rows = []
            for row in conn.execute(sql, params):
                item = dict_row(row)
                item["attributes"] = json.loads(item.pop("attributes_json") or "{}")
                item["specialized"] = get_specialized_unit(conn, item["layer_name"], item["id"])
                rows.append(item)
            return self.json_response({"units": rows})

    def weather(self):
        url = "https://wttr.in/{}?format=j1&lang=zh".format(urllib.parse.quote(WEATHER_CITY))
        request = urllib.request.Request(url, headers={"User-Agent": "AlexiuGIS/1.0"})
        try:
            with urllib.request.urlopen(request, timeout=6) as response:
                payload = json.loads(response.read().decode("utf-8"))
            current = (payload.get("current_condition") or [{}])[0]
            today = (payload.get("weather") or [{}])[0]
            condition_raw = ((current.get("lang_zh") or [{}])[0].get("value") or (current.get("weatherDesc") or [{}])[0].get("value") or "")
            condition = translate_weather_condition(condition_raw)
            return self.json_response({
                "city": WEATHER_DISPLAY_CITY,
                "condition": condition,
                "temperature": current.get("temp_C") or "",
                "min_temperature": today.get("mintempC") or "",
                "max_temperature": today.get("maxtempC") or "",
                "humidity": current.get("humidity") or "",
                "wind": current.get("windspeedKmph") or "",
                "updated_at": now_ts(),
                "source": "wttr.in",
            })
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError, IndexError) as exc:
            return self.json_response({"error": "\u5929\u6c14\u83b7\u53d6\u5931\u8d25", "detail": str(exc), "updated_at": now_ts()}, HTTPStatus.BAD_GATEWAY)

    def create_unit(self, user):
        body = self.read_json()
        self.validate_unit(body)
        with connect_db() as conn:
            self.enforce_underground_space_department(conn, user, body)
            self.enforce_unit_department(conn, user, body)
            cursor = conn.execute(
                """
                INSERT INTO units(
                    name, unit_type, layer_id, address, longitude, latitude, coordinate_status,
                    responsible_department_id, contact_name, contact_phone, status, audit_status,
                    attributes_json, remark, source_name, created_by, updated_by, created_at, updated_at
                )
                VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                self.unit_params(body, user["id"], user["id"], created=True),
            )
            unit_id = cursor.lastrowid
            self.audit(conn, user["id"], "新增点位", "unit", unit_id, body.get("name", ""))
            return self.json_response({"ok": True, "id": unit_id}, HTTPStatus.CREATED)

    def update_unit(self, user, unit_id):
        body = self.read_json()
        self.validate_unit(body)
        with connect_db() as conn:
            self.enforce_underground_space_department(conn, user, body)
            exists = conn.execute("SELECT id, responsible_department_id FROM units WHERE id = ? AND archived_at IS NULL", (unit_id,)).fetchone()
            if not exists:
                return self.json_response({"error": "点位不存在或已归档"}, HTTPStatus.NOT_FOUND)
            if not self.unit_in_user_region(conn, user, unit_id):
                return self.json_response({"error": "无权修改其他区域的点位"}, HTTPStatus.FORBIDDEN)
            self.enforce_unit_department(conn, user, body)
            conn.execute(
                """
                UPDATE units SET
                    name = ?, unit_type = ?, layer_id = ?, address = ?, longitude = ?, latitude = ?,
                    coordinate_status = ?, responsible_department_id = ?, contact_name = ?,
                    contact_phone = ?, status = ?, audit_status = ?, attributes_json = ?,
                    remark = ?, source_name = ?, updated_by = ?, updated_at = ?
                WHERE id = ?
                """,
                self.unit_params(body, user["id"], None, created=False) + (unit_id,),
            )
            self.audit(conn, user["id"], "更新点位", "unit", unit_id, body.get("name", ""))
            return self.json_response({"ok": True})

    def archive_unit(self, user, unit_id):
        with connect_db() as conn:
            existing = conn.execute("SELECT responsible_department_id FROM units WHERE id = ? AND archived_at IS NULL", (unit_id,)).fetchone()
            if not existing:
                return self.json_response({"error": '点位不存在或已归档'}, HTTPStatus.NOT_FOUND)
            if not self.unit_in_user_region(conn, user, unit_id):
                return self.json_response({"error": '无权归档其他区域的点位'}, HTTPStatus.FORBIDDEN)
            conn.execute("UPDATE units SET archived_at = ?, updated_by = ?, updated_at = ? WHERE id = ?", (now_ts(), user["id"], now_ts(), unit_id))
            self.audit(conn, user["id"], "归档点位", "unit", unit_id, "")
            return self.json_response({"ok": True})

    def enforce_unit_department(self, conn, user, body):
        if is_admin_role(user["role"]):
            return
        department_id = int(body["responsible_department_id"]) if body.get("responsible_department_id") else user["department_id"]
        if not self.department_in_user_region(conn, user, department_id):
            raise ValueError('责任单位不属于当前用户区域')
        body["responsible_department_id"] = department_id

    def enforce_underground_space_department(self, conn, user, body):
        layer = conn.execute("SELECT name FROM layers WHERE id = ?", (int(body["layer_id"]),)).fetchone()
        if layer and layer["name"] == "地下空间":
            if is_admin_role(user["role"]):
                department = conn.execute("SELECT id FROM departments WHERE name = '住建部门'").fetchone()
            else:
                department = conn.execute(
                    "SELECT id FROM departments WHERE region = ? AND name LIKE ? ORDER BY id LIMIT 1",
                    (user.get("department_region"), "%住建%"),
                ).fetchone()
            if department:
                body["responsible_department_id"] = department["id"]

    def validate_unit(self, body):
        if not (body.get("name") or "").strip():
            raise ValueError("name required")
        if not (body.get("unit_type") or "").strip():
            raise ValueError("unit_type required")
        if not body.get("layer_id"):
            raise ValueError("layer_id required")

    def unit_params(self, body, updated_by, created_by=None, created=False):
        lng = json_value(body.get("longitude"))
        lat = json_value(body.get("latitude"))
        coordinate_status = body.get("coordinate_status") or ("已定位" if lng is not None and lat is not None else "待补充")
        attrs = body.get("attributes") or {}
        common = (
            body.get("name", "").strip(),
            body.get("unit_type", "").strip(),
            int(body.get("layer_id")),
            body.get("address", "").strip(),
            float(lng) if lng is not None else None,
            float(lat) if lat is not None else None,
            coordinate_status,
            int(body["responsible_department_id"]) if body.get("responsible_department_id") else None,
            body.get("contact_name", "").strip(),
            body.get("contact_phone", "").strip(),
            body.get("status", "待核实").strip(),
            body.get("audit_status", "待审核").strip(),
            json.dumps(attrs, ensure_ascii=False),
            body.get("remark", "").strip(),
            body.get("source_name", "").strip(),
        )
        if created:
            return common + (created_by, updated_by, now_ts(), now_ts())
        return common + (updated_by, now_ts())

    def users(self):
        with connect_db() as conn:
            rows = conn.execute(
                """
                SELECT u.id, u.username, u.display_name, u.phone, u.department_id, u.role_id, u.is_active, u.created_at,
                       d.name AS department, d.region AS department_region, r.name AS role
                FROM users u
                LEFT JOIN departments d ON d.id = u.department_id
                JOIN roles r ON r.id = u.role_id
                ORDER BY u.id
                """
            ).fetchall()
            return self.json_response({"users": [dict_row(row) for row in rows]})

    def departments(self):
        with connect_db() as conn:
            rows = conn.execute(
                """
                SELECT d.id, d.name, d.duty, d.region, d.created_at,
                       COUNT(DISTINCT u.id) AS user_count,
                       COUNT(DISTINCT unit.id) AS unit_count
                FROM departments d
                LEFT JOIN users u ON u.department_id = d.id
                LEFT JOIN units unit ON unit.responsible_department_id = d.id AND unit.archived_at IS NULL
                GROUP BY d.id
                ORDER BY d.region, d.id
                """
            ).fetchall()
            return self.json_response({"departments": [dict_row(row) for row in rows]})

    def create_department(self, user):
        body = self.read_json()
        name = (body.get("name") or "").strip()
        region = (body.get("region") or REGION_JINGYUE).strip()
        duty = (body.get("duty") or "").strip()
        if not name:
            return self.json_response({"error": "部门名称不能为空"}, HTTPStatus.BAD_REQUEST)
        if region not in (REGION_JINGYUE, REGION_NANGUAN):
            return self.json_response({"error": "区域只能选择净月或南关"}, HTTPStatus.BAD_REQUEST)
        with connect_db() as conn:
            cursor = conn.execute(
                "INSERT INTO departments(name, duty, region, created_at) VALUES(?, ?, ?, ?)",
                (name, duty, region, now_ts()),
            )
            self.audit(conn, user["id"], "新增部门", "department", cursor.lastrowid, name)
            return self.json_response({"ok": True, "id": cursor.lastrowid}, HTTPStatus.CREATED)

    def update_department(self, user, department_id):
        body = self.read_json()
        name = (body.get("name") or "").strip()
        region = (body.get("region") or REGION_JINGYUE).strip()
        duty = (body.get("duty") or "").strip()
        if not name:
            return self.json_response({"error": "部门名称不能为空"}, HTTPStatus.BAD_REQUEST)
        if region not in (REGION_JINGYUE, REGION_NANGUAN):
            return self.json_response({"error": "区域只能选择净月或南关"}, HTTPStatus.BAD_REQUEST)
        with connect_db() as conn:
            if not conn.execute("SELECT id FROM departments WHERE id = ?", (department_id,)).fetchone():
                return self.json_response({"error": "部门不存在"}, HTTPStatus.NOT_FOUND)
            conn.execute("UPDATE departments SET name = ?, duty = ?, region = ? WHERE id = ?", (name, duty, region, department_id))
            self.audit(conn, user["id"], "修改部门", "department", department_id, name)
            return self.json_response({"ok": True})

    def delete_department(self, user, department_id):
        with connect_db() as conn:
            row = conn.execute("SELECT name FROM departments WHERE id = ?", (department_id,)).fetchone()
            if not row:
                return self.json_response({"error": "部门不存在"}, HTTPStatus.NOT_FOUND)
            user_count = conn.execute("SELECT COUNT(*) AS total FROM users WHERE department_id = ?", (department_id,)).fetchone()["total"]
            unit_count = conn.execute("SELECT COUNT(*) AS total FROM units WHERE responsible_department_id = ? AND archived_at IS NULL", (department_id,)).fetchone()["total"]
            if user_count:
                return self.json_response({"error": "该部门已被用户引用，不能删除"}, HTTPStatus.BAD_REQUEST)
            if unit_count:
                conn.execute(
                    "UPDATE units SET responsible_department_id = NULL, updated_by = ?, updated_at = ? WHERE responsible_department_id = ? AND archived_at IS NULL",
                    (user["id"], now_ts(), department_id),
                )
            conn.execute("DELETE FROM departments WHERE id = ?", (department_id,))
            self.audit(conn, user["id"], "删除部门", "department", department_id, row["name"])
            return self.json_response({"ok": True})

    def create_user(self, user):
        body = self.read_json()
        if not body.get("username") or not body.get("password"):
            return self.json_response({"error": "用户名和密码不能为空"}, HTTPStatus.BAD_REQUEST)
        salt, password_hash = hash_password(body["password"])
        with connect_db() as conn:
            cursor = conn.execute(
                """
                INSERT INTO users(username, display_name, department_id, role_id, phone, salt, password_hash, created_at, updated_at)
                VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    body["username"].strip(),
                    body.get("display_name", body["username"]).strip(),
                    int(body["department_id"]) if body.get("department_id") else None,
                    int(body["role_id"]),
                    body.get("phone", "").strip(),
                    salt,
                    password_hash,
                    now_ts(),
                    now_ts(),
                ),
            )
            self.audit(conn, user["id"], "新增用户", "user", cursor.lastrowid, body["username"])
            return self.json_response({"ok": True, "id": cursor.lastrowid}, HTTPStatus.CREATED)

    def update_user(self, operator, user_id):
        body = self.read_json()
        username = (body.get("username") or "").strip()
        display_name = (body.get("display_name") or "").strip()
        if not username or not display_name or not body.get("role_id"):
            return self.json_response({"error": "登录名、姓名和角色不能为空"}, HTTPStatus.BAD_REQUEST)
        with connect_db() as conn:
            if not conn.execute("SELECT id FROM users WHERE id = ?", (user_id,)).fetchone():
                return self.json_response({"error": '用户不存在'}, HTTPStatus.NOT_FOUND)
            values = [username, display_name, int(body["department_id"]) if body.get("department_id") else None, int(body["role_id"]), (body.get("phone") or "").strip(), now_ts(), user_id]
            sql = "UPDATE users SET username = ?, display_name = ?, department_id = ?, role_id = ?, phone = ?, updated_at = ?"
            password = body.get("password") or ""
            if password:
                salt, password_hash = hash_password(password)
                sql += ", salt = ?, password_hash = ?"
                values = values[:-1] + [salt, password_hash, user_id]
            conn.execute(sql + " WHERE id = ?", values)
            self.audit(conn, operator["id"], '修改用户', "user", user_id, username)
            return self.json_response({"ok": True})

    def audit_logs(self):
        with connect_db() as conn:
            rows = conn.execute(
                """
                SELECT a.*, u.display_name AS user_name
                FROM audit_logs a
                LEFT JOIN users u ON u.id = a.user_id
                ORDER BY a.created_at DESC
                LIMIT 80
                """
            ).fetchall()
            return self.json_response({"logs": [dict_row(row) for row in rows]})
    def import_issues(self):
        with connect_db() as conn:
            counts = {
                row["source_name"]: row["count"]
                for row in conn.execute(
                    """
                    SELECT source_name, COUNT(*) AS count
                    FROM units
                    WHERE archived_at IS NULL AND source_name != ''
                    GROUP BY source_name
                    """
                ).fetchall()
            }

        sources = [
            {
                "name": name,
                "layer_name": layer_name,
                "file_path": "",
                "status": "已导入" if counts.get(name, 0) else "待导入",
                "imported_rows": counts.get(name, 0),
                "issue_count": 0,
            }
            for name, layer_name, _ in EXPECTED_SOURCE_TABLES
        ]
        return self.json_response({"sources": sources, "issues": []})


def main():
    init_db()
#    host = os.environ.get("ALEXIUGIS_HOST", "127.0.0.1")
    host = os.environ.get("ALEXIUGIS_HOST", "0.0.0.0")
    port = int(os.environ.get("ALEXIUGIS_PORT", "8000"))
    server = ThreadingHTTPServer((host, port), AppHandler)
    print(f"AlexiuGIS backend running at http://{host}:{port}")
    server.serve_forever()


if __name__ == "__main__":
    main()




