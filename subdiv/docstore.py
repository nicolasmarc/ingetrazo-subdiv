"""One place for what SubD keeps in the document besides the cages: the reference
pictures ("refs") and the sketch curves ("curves"). Each block reads and writes only its
own key, so saving one never loses the other."""
from __future__ import annotations


def read(app) -> dict:
    try:
        data = app.document_data(default={})
    except Exception:                                        # noqa: BLE001
        return {}
    return data if isinstance(data, dict) else {}


def write_key(app, key, value) -> None:
    data = read(app)
    data[key] = value
    app.set_document_data(data)
