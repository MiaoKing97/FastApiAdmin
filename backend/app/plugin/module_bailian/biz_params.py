"""百炼 biz_params：应用配置只声明字段，值由调用方或平台测试时传入。"""

from typing import Any

META_KEY = "__meta"
META_VERSION = "biz_schema_v1"
FIELDS_KEY = "fields"
ENABLED_KEY = "__biz_params_enabled"


def is_schema_document(data: dict[str, Any] | None) -> bool:
    return bool(data and data.get(META_KEY) == META_VERSION and isinstance(data.get(FIELDS_KEY), list))


def legacy_dict_to_fields(data: dict[str, Any]) -> list[dict[str, Any]]:
    """旧版 default_parameters 为平铺键值；转为仅字段定义（丢弃固定默认值）。"""
    fields: list[dict[str, Any]] = []
    for key, value in data.items():
        if key.startswith("__"):
            continue
        if value is None or value == "":
            ftype = "string"
        elif isinstance(value, bool):
            ftype = "boolean"
        elif isinstance(value, (int, float)) and not isinstance(value, bool):
            ftype = "number"
        elif isinstance(value, dict):
            ftype = "json"
        else:
            ftype = "string"
        fields.append({"key": key, "type": ftype})
    return fields


def _schema_field_items(data: dict[str, Any]) -> list[dict[str, Any]]:
    """从 schema 文档解析字段列表（不判断 enabled，避免与 list_biz_fields 递归）。"""
    if not is_schema_document(data):
        return []
    items: list[dict[str, Any]] = []
    for f in data.get(FIELDS_KEY) or []:
        if not isinstance(f, dict) or not str(f.get("key", "")).strip():
            continue
        item: dict[str, Any] = {
            "key": str(f.get("key", "")),
            "type": f.get("type") or "string",
            "label": f.get("label") or f.get("key"),
        }
        ph = f.get("test_placeholder")
        if ph is not None and ph != "":
            item["test_placeholder"] = ph
        items.append(item)
    return items


def biz_params_enabled(data: dict[str, Any] | None) -> bool:
    """该应用是否向百炼传递 input.biz_params（与阿里云应用是否配置变量一致）。"""
    if not data:
        return False
    if is_schema_document(data):
        if ENABLED_KEY in data:
            return bool(data.get(ENABLED_KEY))
        return bool(_schema_field_items(data))
    legacy_fields = legacy_dict_to_fields(data)
    return bool(legacy_fields)


def normalize_app_parameters(data: dict[str, Any] | None) -> dict[str, Any] | None:
    """保存前：仅保留字段 schema，不存默认值。"""
    if data is None:
        return None
    if is_schema_document(data):
        fields = []
        for item in data.get(FIELDS_KEY) or []:
            if not isinstance(item, dict):
                continue
            key = str(item.get("key") or "").strip()
            if not key:
                continue
            placeholder = item.get("test_placeholder")
            field_def: dict[str, Any] = {
                "key": key,
                "type": item.get("type") or "string",
                "label": (item.get("label") or "").strip() or key,
            }
            if placeholder is not None and placeholder != "":
                field_def["test_placeholder"] = placeholder
            fields.append(field_def)
        enabled = data.get(ENABLED_KEY)
        if enabled is None:
            enabled = bool(fields)
        doc: dict[str, Any] = {
            META_KEY: META_VERSION,
            FIELDS_KEY: fields,
            ENABLED_KEY: bool(enabled),
        }
        return doc
    if not data:
        return {META_KEY: META_VERSION, FIELDS_KEY: [], ENABLED_KEY: False}
    legacy_fields = legacy_dict_to_fields(data)
    return {
        META_KEY: META_VERSION,
        FIELDS_KEY: legacy_fields,
        ENABLED_KEY: bool(legacy_fields),
    }


def list_biz_fields(data: dict[str, Any] | None) -> list[dict[str, Any]]:
    """返回已声明字段；未启用 biz_params 时始终为空（智能对话/对外均不展示）。"""
    if not data or not biz_params_enabled(data):
        return []
    if is_schema_document(data):
        return _schema_field_items(data)
    return [
        {"key": f["key"], "type": f["type"], "label": f["key"]}
        for f in legacy_dict_to_fields(data or {})
    ]


def merge_runtime_biz_params(
    app_parameters: dict[str, Any] | None,
    runtime: dict[str, Any] | None,
) -> dict[str, Any]:
    """
    合并本次调用传入的值；应用配置只提供字段名，不提供默认固定值。
    仅包含非空值，且键须在已声明字段中（未声明的键仍允许传入，便于兼容）。
    """
    if not biz_params_enabled(app_parameters):
        return {}
    declared = {f["key"] for f in list_biz_fields(app_parameters)}
    out: dict[str, Any] = {}
    for key, value in (runtime or {}).items():
        if value is None or value == "":
            continue
        if declared and key not in declared:
            continue
        out[key] = value
    return out