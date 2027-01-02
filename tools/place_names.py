"""Names of businesses as a person would write them. Used by build_places.py.

    python -I -m doctest tools/place_names.py
"""
import re
import unicodedata

# Known by their letters. With no vowels a word is taken as one anyway.
_LETTERS = {
    'AMT', 'CCI', 'CNE', 'CNT', 'EPMAPS', 'EPN', 'ESPE', 'FLACSO', 'IESS', 'II', 'III', 'INEC',
    'IV', 'JEP', 'LED', 'ONU', 'PUCE', 'SRI', 'UDLA', 'UIO', 'UISEK', 'UNIR', 'UPS', 'USFQ',
    'UTE', 'VI', 'VII', 'VIP',
}
# Of those, the ones no name uses as a plain word.
_ALWAYS = {'cnt', 'epmaps', 'epn', 'flacso', 'iess', 'puce', 'udla', 'uio', 'uisek', 'usfq'}
_LINKS = {'a', 'al', 'con', 'de', 'del', 'e', 'en', 'para', 'por', 'y'}
_ARTICLES = {'el', 'la', 'las', 'los'}
_JOINS = {'e', 'y'}  # what comes after is another name: "y El Telégrafo"
# Where the whole city is, said once more at the end of a name.
_TAIL = re.compile(r'\s*[-,]\s*Quito,?\s+Ecuador$|(?<=Quito), Ecuador$', re.I)
_WORD = re.compile(r"[^\W\d_]+(?:['’´`][^\W\d_]+)*")

# Wikipedia in Swedish named many of Quito's rivers and hills.
_SWEDISH = re.compile(r'\s*\((?:periodiskt )?(?:vattendrag|berg|kulle|ort|dal|sjö)\b[^)]*\)')


def tidy(s):
    r"""Without ornaments, and with its punctuation in place.

    >>> tidy('San Juan..!! (centro Historico)')
    'San Juan (centro Historico)'
    >>> tidy('MULTICINES :: Ecuador ::')
    'MULTICINES Ecuador'
    >>> tidy('Tacos \u2022 Quito'), tidy('La Tola Grande ,tumbaco'), tidy('Huawei Co., Ltd.')
    ('Tacos, Quito', 'La Tola Grande, tumbaco', 'Huawei Co., Ltd.')
    >>> tidy('Produvic ( Productos Vitales'), tidy('The Attic Bar)'), tidy('elpicadito_')
    ('Produvic (Productos Vitales)', 'The Attic Bar', 'elpicadito')
    >>> tidy('Arkanus | Pradera'), tidy('.Clinapiel S.A'), tidy('Trivo : Portal')
    ('Arkanus, Pradera', 'Clinapiel S.A', 'Trivo: Portal')
    >>> tidy('Clip Total\u00ae \U0001f488'), tidy('\U0001d644\U0001d647'), tidy('DEL PRADO .com.ec')
    ('Clip Total', 'IL', 'DEL PRADO .com.ec')
    """
    s = s.replace('\\n', '\n')
    s = ''.join(
        unicodedata.normalize('NFKC', c) if 0x1D400 <= ord(c) <= 0x1D7FF else c
        for c in s
        if unicodedata.category(c) not in ('So', 'Co', 'Cf', 'Cn') and not 0xFE00 <= ord(c) <= 0xFE0F
        or c == '°'
    )
    s = re.sub(r'\s+[\u2022\u00b7]\s+|\s*[|]\s*', ', ', s.strip(' \u2022\u00b7|\n'))
    s = re.sub(r'\s*[\u2022\u00b7]\s*|\s*::\s*', ' ', s)
    s = re.sub(r'[.!,]*(?:!!|\.\.|,,)[.!,]*', lambda m: ', ' if set(m[0]) == {','} else ' ', s)
    s = re.sub(r'\s+([,.;:!)])(?=\s|$)', r'\1', re.sub(r'\s+,(?=\S)', ', ', s))
    s = re.sub(r'\(\s+', '(', s)
    if s.count('(') > s.count(')'):
        s = s.rstrip() + ')'
    elif s.count(')') > s.count('(') == 0:
        s = s.replace(')', '')
    s = re.sub(r'^[\s.,;:_|*!-]+(?!com\b)|[\s,;:_/&|*-]+$', '', s)
    return re.sub(r'\s+', ' ', s)


def _recase(name, upper=True):
    """Every word written as in a title; with [upper], capitals are not meant."""
    before = ''

    def word(m):
        nonlocal before
        w, low = m[0], m[0].lower()
        if len(w) > 4 and sum(c.isupper() for c in w) > 0.7 * len(w):
            w = w.upper()
        first, last, before = not before, before, low
        if w.isupper() and (not upper or w in _LETTERS or not re.search('[aeiouáéíóúy]', low)):
            return w
        if not (w.isupper() or w.islower()) or w.islower() and name[:m.start()].endswith('.'):
            return w
        if not first and (low in _LINKS or low in _ARTICLES and last in _LINKS - _JOINS):
            return low
        return w[0].upper() + low[1:]

    return _WORD.sub(word, name)


def clean_name(name):
    """
    >>> clean_name('Cajero JEP SAN JOSE DE MORAN QUITO')
    'Cajero JEP San Jose de Moran Quito'
    >>> clean_name('Cajero JEP VIA VALLE DE LOS CHILLOS'), clean_name('MOI’S PELUQUERIA')
    ('Cajero JEP Via Valle de los Chillos', 'Moi’s Peluqueria')
    >>> clean_name('colegio nacional mejia'), clean_name('fisioterapia.ec')
    ('Colegio Nacional Mejia', 'fisioterapia.ec')
    >>> clean_name('Muebles Leo\\'S'), clean_name('Topshine Uio'), clean_name('Sol S.a.')
    ("Muebles Leo's", 'Topshine UIO', 'Sol S.A.')
    >>> clean_name('Especialistas En El Cuidado De La Piel'), clean_name('Estadio de La Tola')
    ('Especialistas en el Cuidado de la Piel', 'Estadio de La Tola')
    >>> clean_name('El Tiempo Y El Telégrafo'), clean_name('Parroquia De ZÁMbiza')
    ('El Tiempo y El Telégrafo', 'Parroquia de Zámbiza')
    >>> clean_name('Colegio MontÚFar'), clean_name('AsesorÍA'), clean_name('DEL PRADO .com.ec')
    ('Colegio Montúfar', 'Asesoría', 'Del Prado .com.ec')
    >>> clean_name('ILUMINACIóN LED QUITO'), clean_name('cafedelrio_uio')
    ('Iluminación LED Quito', 'cafedelrio_uio')
    >>> clean_name('Quebrada Raya (vattendrag i Ecuador, lat -0,10)'), clean_name('KFC')
    ('Quebrada Raya', 'KFC')
    >>> clean_name('San Juan..!! (centro Historico)'), clean_name('CLINIQ Lab')
    ('San Juan (Centro Historico)', 'Cliniq Lab')
    >>> clean_name('Liceo Campoverde - Quito, Ecuador'), clean_name('Odontología en Quito, Ecuador')
    ('Liceo Campoverde', 'Odontología en Quito')
    >>> clean_name('Banco Central del Ecuador'), clean_name('Hostal Helbling- Quito Ecuador')
    ('Banco Central del Ecuador', 'Hostal Helbling')
    """
    name = _TAIL.sub('', tidy(_SWEDISH.sub('', name)))
    letters = [c for c in name if c.isalpha()]
    shouted = sum(c.isupper() for c in letters) > 0.6 * len(letters)
    if shouted and re.search(r'[^\W\d_]{5}', name):
        name = _recase(name)
    elif name.islower() and len(name) > 3 and not re.search(r'[._@/\d]', name):
        name = _recase(name)
    name = re.sub(r"(?<=\w)(['’´`])S\b", r'\1s', name)
    name = re.sub(r'\bS\.a\b', 'S.A', name)
    name = re.sub(r'(?<=\()[a-zñáéíóú]', lambda m: m[0].upper(), name)
    links = r'(?<=[\w,)] )(?:Y|(?:De|Del|En|Para|Con|Por|Al)(?: (?:El|La|Las|Los))?)(?= \S)'
    name = re.sub(links, lambda m: m[0].lower(), name)
    # What a careless program makes of "ZÁMBIZA" and "TELÉFONO".
    broken = r'(?<=[^\W\d_])[ÁÉÍÓÚÑ][A-ZÑ](?=[a-zñáéíóú])|(?<=[a-zñáéíóú])[ÁÉÍÓÚÑ][A-ZÑ]\b'
    name = re.sub(broken, lambda m: m[0].lower(), name)
    name = re.sub(r'\b(QUITO|ECUADOR)\b', lambda m: m[0].title(), name)
    if re.search('[_@]', name):
        return name
    return _WORD.sub(lambda m: m[0].upper() if m[0].lower() in _ALWAYS else m[0], name)
