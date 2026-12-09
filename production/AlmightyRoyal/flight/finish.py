"""Assemble The Golden Way from the previously delivered film and new takes."""

import sys
from procession import handles, m, previous, work
from flight_delivery import finish_edit

edition = "The Golden Way"
prior_phone = m.folder / "Song 11 - Into the Procession - Phone.mp4"


def finish(rate, preview_start=140, preview_length=22, preview_title="Kings Reveal"):
    finish_edit(
        rate,
        edition=edition,
        master=previous,
        phone=prior_phone,
        windows=handles,
        takes=work,
        preview_start=preview_start,
        preview_length=preview_length,
        preview_title=preview_title,
    )


if __name__ == "__main__":
    finish(int(sys.argv[1]))
