import hashlib
from tkinter import messagebox


ALLOWED_SHA256 = {
    "341886F1CDB9F5B63813EFE888E3EFC0BAFC42B693499FB1E0117A9E968642F6",
}


def validate_rom(rom_path):
    try:
        digest = hashlib.sha256()

        with open(rom_path, "rb") as rom_file:
            for block in iter(lambda: rom_file.read(1024 * 1024), b""):
                digest.update(block)

    except OSError:
        messagebox.showerror("Invalid ROM", "Could not read the ROM file.")
        return False

    rom_hash = digest.hexdigest().upper()

    if rom_hash not in ALLOWED_SHA256:
        messagebox.showerror("Invalid ROM", "This ROM is not approved.")
        return False

    return True
