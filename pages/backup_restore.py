
import sqlite3
import tempfile
import os
from datetime import datetime
from pathlib import Path

import streamlit as st

from db_functions import DB_PATH, authenticate_user


REQUIRED_TABLES = {
    "users",
    "customers",
    "invoices",
    "payments",
}


def verify_credentials(username, password):
    if not username or not password:
        return False

    try:
        return authenticate_user(username, password) is not None
    except Exception:
        return False


def validate_database(file_path):
    try:
        conn = sqlite3.connect(str(file_path))
        try:
            result = conn.execute("PRAGMA integrity_check").fetchone()
            if not result or result[0] != "ok":
                return False, "Database integrity check failed."

            tables = {
                row[0]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }

            if not REQUIRED_TABLES.issubset(tables):
                return False, "This file does not contain the required MK Agro tables."

            return True, "Database is valid."
        finally:
            conn.close()
    except Exception:
        return False, "The uploaded file is not a valid SQLite database."


def create_backup_file():
    db_path = Path(DB_PATH)

    if not db_path.exists():
        raise FileNotFoundError("The MK Agro database was not found.")

    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as temp:
        backup_path = Path(temp.name)

    try:
        source = sqlite3.connect(str(db_path), timeout=30)
        destination = sqlite3.connect(str(backup_path))

        try:
            source.backup(destination)
        finally:
            destination.close()
            source.close()

        return backup_path
    except Exception:
        backup_path.unlink(missing_ok=True)
        raise


def restore_database(uploaded_bytes):
    db_path = Path(DB_PATH)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    new_path = None
    safety_path = None

    try:
        with tempfile.NamedTemporaryFile(
            suffix=".db", dir=str(db_path.parent), delete=False
        ) as temp:
            temp.write(uploaded_bytes)
            new_path = Path(temp.name)

        valid, message = validate_database(new_path)
        if not valid:
            raise ValueError(message)

        # Preserve the current database before restoration.
        safety_path = create_backup_file()

        # Make sure SQLite has checkpointed its current WAL.
        conn = sqlite3.connect(str(db_path), timeout=30)
        try:
            result = conn.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
            if result and result[0] != 0:
                raise RuntimeError(
                    "The database is busy. Ask all users to log out and try again."
                )
        finally:
            conn.close()

        # IMPORTANT: restore only while other users are logged out
        # and no other process is writing to the database.
        for suffix in ("-wal", "-shm"):
            sidecar = Path(str(db_path) + suffix)
            if sidecar.exists():
                sidecar.unlink()

        os.replace(str(new_path), str(db_path))
        new_path = None

        return str(safety_path)

    finally:
        if new_path and new_path.exists():
            new_path.unlink()


def main():
    st.title("🛡️ MK Agro Backup & Restore")
    st.write("Download a database backup or restore a previous backup.")

    st.warning(
        "Restoring replaces the current database. All users must log out "
        "before restoration. Always keep a separate copy of your backup."
    )

    with st.expander("Verify account credentials", expanded=True):
        username = st.text_input(
            "Account username", key="backup_username"
        )
        password = st.text_input(
            "Account password",
            type="password",
            key="backup_password",
        )
        verified = st.button("Verify Account", type="primary")

        if verified:
            if verify_credentials(username, password):
                st.session_state["backup_verified"] = True
                st.session_state["backup_verified_username"] = username
                st.success("Credentials verified for this session.")
            else:
                st.session_state["backup_verified"] = False
                st.error("Invalid username or password.")

    if not st.session_state.get("backup_verified", False):
        st.info("Verify your account to access backup and restore tools.")
        return

    st.divider()
    st.subheader("1. Download a Backup")

    if st.button("Prepare Latest Backup"):
        backup_path = None
        try:
            backup_path = create_backup_file()
            st.session_state["backup_bytes"] = backup_path.read_bytes()
            st.session_state["backup_filename"] = (
                "mk_agro_backup_"
                + datetime.now().strftime("%Y%m%d_%H%M%S")
                + ".db"
            )
            st.success("Backup prepared successfully.")
        except Exception as exc:
            st.error(f"Could not create backup: {exc}")
        finally:
            if backup_path and backup_path.exists():
                backup_path.unlink()

    if st.session_state.get("backup_bytes"):
        st.download_button(
            "⬇️ Download MK Agro Backup",
            data=st.session_state["backup_bytes"],
            file_name=st.session_state["backup_filename"],
            mime="application/octet-stream",
        )

    st.divider()
    st.subheader("2. Restore a Backup")

    uploaded_file = st.file_uploader(
        "Choose a previous MK Agro .db backup",
        type=["db"],
        key="restore_upload",
    )

    st.error(
        "Restoration replaces all current customers, invoices and payments "
        "with the contents of the selected backup."
    )

    confirm = st.checkbox(
        "I understand that newer records may be lost.",
        key="restore_confirm",
    )

    if st.button("Restore Database", type="primary"):
        if not uploaded_file:
            st.error("Please select a backup file.")
        elif not confirm:
            st.error("Please confirm that you understand the consequences.")
        else:
            try:
                safety_path = restore_database(uploaded_file.getvalue())
                st.success(
                    "Database restored. The previous database backup was "
                    f"saved at: {safety_path}"
                )
                st.warning(
                    "Restart the app and verify customer balances, invoices "
                    "and payments before allowing users to continue."
                )
            except Exception as exc:
                st.error(f"Restore failed: {exc}")


if __name__ == "__main__":
    main()
