import main

main.app.config["PROPAGATE_EXCEPTIONS"] = True
client = main.app.test_client()
with client.session_transaction() as s:
    s["device_id"] = "debug-device"

try:
    with main.get_db() as db:
        db.execute(
            "INSERT INTO quiz_attempts (student_name, topic_slug, score, total, created_at, device_id) "
            "VALUES ('Debug', 'articles', 1, 2, '2026-01-01 10:00:00', 'debug-device')"
        )
    print("status:", client.get("/progress").status_code)
finally:
    with main.get_db() as db:
        db.execute("DELETE FROM quiz_attempts WHERE device_id = 'debug-device'")