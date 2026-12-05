"""Cue one spoken breath at a time and reserve an unlettered gesture before each meaning."""
import re


def page(kind, first, last, *lines, anchor=None, size_limit=None):
    # The final glyph is at rest once 0.86 s has passed. The last 0.54 s is the exit.
    beat = [first, round(first+.86, 2), round(last-.54, 2), last]
    if beat[2]-beat[1] < 4.:
        raise ValueError(f"Short reading hold at {first}")
    return dict(kind=kind, lines=lines, beat=beat, anchor=anchor, sizeLimit=size_limit)


READING = [
    dict(anchor=[525,365], pages=[
        page("saying",20.4,25.92,"How are you?"),
        page("meaning",29.85,35.65,"The first phrase to peace."),
        page("example",36.20,41.75,"The neighbor you meet","in the elevator,"),
        page("example",42.05,47.65,"the friend you pass","in the hallway,"),
        page("example",47.95,54.0,"the grateful people who take care of","and protect the neighborhood…"),
        page("example",54.3,60.1,"Greet those you see every day","or pass by casually"),
        page("example",60.4,66.15,"with a hearfelt hello."),
    ]),
    dict(anchor=[1415,348], pages=[
        page("saying",66.7,72.25,"Thank you."),
        page("saying",72.58,78.2,"It's all thanks to you."),
        page("saying",78.48,84.12,"You've worked hard."),
        page("meaning",87.45,93.45,"Express gratitude even for small efforts","and acts of kindness."),
        page("example",93.85,99.55,"Express your gratitude for the hands","that prepared a warm meal for you"),
        page("example",99.9,105.72,"and the kindness that drove you","safely to your destination."),
        page("example",106.35,112.05,"As warm hearts come and go,"),
        page("example",112.4,118.35,"happiness blooms","in your familiar daily life."),
    ]),
    dict(anchor=[500,354], pages=[
        page("saying",146.55,152.38,"It's okay. I understand."),
        page("meaning",157.78,163.76,"A phrase of forgivness","that embraces faults."),
        page("example",164.12,169.87,"Anyone can make mistakes."),
        page("example",170.21,176.15,"Kindly embrace those","in awkward situations"),
        page("example",176.53,182.12,"with generosity."),
    ]),
    dict(anchor=[1400,354], pages=[
        page("saying",185.35,191.36,"Please, after you."),
        page("meaning",199.95,206.28,"When feeling impatient,","take a breath and yield to others.",anchor=[1010,139],size_limit=63),
        page("example",206.75,212.75,"At the subway turnstile,","supermarket checkout, or behind the wheel…",anchor=[1000,144],size_limit=61),
        page("example",213.2,219.12,"try yielding first","in busy situations.",anchor=[1000,147],size_limit=60),
        page("example",219.50,225.68,"A moment of patience","brings peace to your day.",anchor=[1555,124],size_limit=60),
    ]),
]


def verify(copy):
    previous = 0.
    for group, (_, saying, meaning, example) in zip(READING, copy, strict=True):
        pages = group["pages"]
        for p in pages:
            if p["beat"][0] < previous:
                raise ValueError(f"Two readings overlap at {p['beat'][0]}")
            previous = p["beat"][3]
        for kind, original in zip(("saying","meaning","example"),(saying,meaning,example),strict=True):
            words = " ".join(" ".join(p["lines"]) for p in pages if p["kind"]==kind)
            if re.sub(r"\s+"," ", words) != " ".join(original):
                raise ValueError(f"Verbatim {kind} text does not round-trip: {words}")
    return READING
