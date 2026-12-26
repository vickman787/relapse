def check():
    import time
    import idna

    control = idna.encode("example") == b"example"
    probe = "\u0620" + "\u0600" * 4000 + "\u0620"
    start = time.monotonic()
    try:
        idna.encode(probe)
        refused = False
    except idna.IDNAError:
        refused = True
    elapsed = time.monotonic() - start

    if elapsed > 0.05 or not refused:
        state = "open"
        if refused:
            saw = "The long dummy name was refused only after a long delay."
        else:
            saw = "The long dummy name was accepted."
    else:
        state = "closed"
        saw = "The long dummy name was refused quickly."
    return {"control": control, "state": state, "saw": saw}
