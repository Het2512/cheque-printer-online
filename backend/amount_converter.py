"""Amount in words using the Indian system (thousand, lakh, crore)."""
ONES = ("Zero One Two Three Four Five Six Seven Eight Nine Ten Eleven Twelve Thirteen "
        "Fourteen Fifteen Sixteen Seventeen Eighteen Nineteen").split()
TENS = "Twenty Thirty Forty Fifty Sixty Seventy Eighty Ninety".split()


def _words(n):
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10 - 2] + (f"-{ONES[n % 10]}" if n % 10 else "")
    for size, name in ((10**7, "Crore"), (10**5, "Lakh"), (1000, "Thousand"), (100, "Hundred")):
        if n >= size:
            rest = f" {_words(n % size)}" if n % size else ""
            return f"{_words(n // size)} {name}{rest}"


def amount_in_words(paise):
    rupees, p = divmod(paise, 100)
    extra = f" and {_words(p)} Paise" if p else ""
    return f"Rupees {_words(rupees)}{extra} Only"