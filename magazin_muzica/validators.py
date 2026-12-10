import re
from datetime import date

from django.core.exceptions import ValidationError


def extrage_cuvinte(text):
    return re.findall(r'[^\W_]+', text or '')


def valideaza_text_majuscula(valoare):
    if not valoare[0].isupper():
        raise ValidationError('Textul trebuie să înceapă cu literă mare.')
    if not all(c.isalpha() or c in ' -' for c in valoare):
        raise ValidationError('Textul poate conține doar litere, spații și cratime.')


def valideaza_majuscula_dupa_separator(valoare):
    if re.search(r'[ -](?![A-ZĂÂÎȘȚ])', valoare):
        raise ValidationError('După spațiu sau cratimă numele trebuie să continue cu literă mare.')


def valideaza_fara_linkuri(valoare):
    if re.search(r'(^|\s)https?://', valoare):
        raise ValidationError('Textul nu poate conține linkuri (http:// sau https://).')
    if re.search(r'[^\W_]+(\.[^\W_]+){2,}', valoare):
        raise ValidationError('Nu sunt permise peste 2 cuvinte legate prin puncte (ex: cuv1.cuv2.cuv3).')


def valideaza_numar_cuvinte(valoare):
    cuvinte = extrage_cuvinte(valoare)
    if not 5 <= len(cuvinte) <= 100:
        raise ValidationError(f'Mesajul trebuie să conțină între 5 și 100 de cuvinte (are {len(cuvinte)}).')
    if any(len(c) > 15 for c in cuvinte):
        raise ValidationError('Un cuvânt din mesaj nu poate avea mai mult de 15 caractere.')


def data_din_cnp(cnp):
    secol = 1900 if cnp[0] in '12' else 2000
    try:
        return date(secol + int(cnp[1:3]), int(cnp[3:5]), int(cnp[5:7]))
    except ValueError:
        return None


def valideaza_cnp(cnp):
    if not cnp.isdigit():
        raise ValidationError('CNP-ul poate conține doar cifre.')
    if cnp[0] not in '1256':
        raise ValidationError('CNP-ul trebuie să înceapă cu 1, 2, 5 sau 6.')
    if data_din_cnp(cnp) is None:
        raise ValidationError('Cifrele 2-7 ale CNP-ului nu formează o dată validă.')


def valideaza_email_netemporar(email):
    if email.lower().endswith(('@guerillamail.com', '@yopmail.com')):
        raise ValidationError('Nu acceptăm adrese de e-mail temporare (guerillamail.com, yopmail.com).')


def valideaza_incepe_cu_majuscula(valoare):
    if not valoare[0].isupper():
        raise ValidationError('Valoarea trebuie să înceapă cu literă mare.')


def valideaza_caractere_produs(valoare):
    if not re.fullmatch(r"[\w\s\-'.&/()]+", valoare):
        raise ValidationError("Sunt permise doar litere, cifre, spații și caracterele - ' . & / ( ).")


def valideaza_telefon(valoare):
    if not re.fullmatch(r'(\+40|0)7\d{8}', valoare):
        raise ValidationError('Telefonul trebuie să fie de forma 07xxxxxxxx sau +407xxxxxxxx.')


def valideaza_strada(valoare):
    if not re.search(r'\d', valoare):
        raise ValidationError('Adresa trebuie să conțină și numărul străzii.')
