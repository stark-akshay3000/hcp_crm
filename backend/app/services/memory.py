def merge(db_record, new_data: dict):
    updated = {}
    record_dict = db_record.__dict__

    for k, v in new_data.items():
        if hasattr(db_record, k):
            old = getattr(db_record, k)

            if v and v != old:
                updated[k] = {"old": old, "new": v}
                setattr(db_record, k, v)

    return db_record, updated