from app.db.repository import InteractionRepository

repo = InteractionRepository()


def merge_with_existing(db_record, new_data: dict):
    """
    FIELD-LEVEL MERGE (CRITICAL)
    Only updates changed fields
    """

    updated_fields = {}

    for key, value in new_data.items():
        old_value = getattr(db_record, key, None)

        if value and value != old_value:
            updated_fields[key] = {
                "old": old_value,
                "new": value
            }
            setattr(db_record, key, value)

    return db_record, updated_fields