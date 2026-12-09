from flight import Flight, labels, out, shots
from award_flight import review_formation


def review():
    review_formation(Flight, shots, labels, out)


if __name__ == "__main__":
    review()
