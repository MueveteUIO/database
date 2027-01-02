"""Builds ../mobile/assets/data/places_uio.json: Quito's points of interest for search.

Source: Overture Maps Places (CDLA Permissive 2.0 / Apache 2.0), monthly
release on the public AWS bucket. The corners come from OpenStreetMap, so the
file is shared under the ODbL. Hand-checked 2026 openings found in the
news come from places_curated_uio.json and are merged on top.

Refresh (about once a month, when Overture publishes a release):

    python -m pip install --user duckdb
    python -P tools/build_places.py fetch  <work_dir>  [release]
    python -P tools/build_places.py build  <work_dir>/quito_places.parquet  <calles.json>  alone
    python -I tools/build_sites.py         <ecuador.osm.pbf>  <calles.json>  <yyyy-mm-dd>
    python -P tools/build_places.py build  <work_dir>/quito_places.parquet  <calles.json>

It is built twice because each file looks at the other: sites_uio.json leaves
out what is already here, and here nothing moves away from where OpenStreetMap
has it. `alone` does not look, so the three steps always give the same files.

After a change in place_names.py, without downloading anything again:

    python tools/build_places.py clean

calles.json is Quito's street network, written by osm_pbf.py. With it, a place
that is far from the corner its own address gives is moved to that corner. Next
to it goes parroquias.json, written by towns.py: outside the city, an address
says its town.

`fetch` reads only Quito's bounding box from the remote Parquet (about
100 MB of transfer, ~10 min) and stores it locally; `build` filters,
translates the categories to Spanish, deduplicates and writes the compact
asset (columns, coordinates as 1e-5 integers) the app indexes on launch.
"""
import json
import math
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import streets  # noqa: E402
from corners import Corners  # noqa: E402
from place_names import clean_name, tidy  # noqa: E402
from towns import Towns  # noqa: E402

# The app's repository, cloned next to this one.
ROOT = Path(__file__).resolve().parents[2] / 'mobile'
OUT = ROOT / 'assets' / 'data' / 'places_uio.json'
DATA = Path(__file__).resolve().parents[1] / 'data'
CURATED = ROOT / 'assets' / 'data' / 'places_curated_uio.json'

DEFAULT_RELEASE = '2026-12-16.0'
# lib/core/geo/quito_bounds.dart
W, S, E, N = -78.62, -0.43, -78.26, 0.05

# Overture's own existence score; below it most entries are stale pages.
MIN_CONFIDENCE = 0.6

# So many businesses on one exact point are not there: it is where Overture's
# sources put an address in Quito that they could not find.
MAX_ON_A_POINT = 20

# A place this far, in metres, from the corner in its own address is not where
# the source says. Checked with the places that are in OpenStreetMap too: from
# here on the corner is right five times out of six; closer, one out of two.
TOO_FAR = 800

# How many businesses must give a building in their address to believe it.
MIN_BUSINESSES = 2

# basic_category -> (Spanish label, group, prior boost). Groups pick the icon.
CATS = {
    'restaurant': ('Restaurante', 'comida', 0),
    'casual_eatery': ('Comida', 'comida', 0),
    'fast_food_restaurant': ('Comida rápida', 'comida', 0),
    'cafe': ('Cafetería', 'comida', 0),
    'coffee_shop': ('Cafetería', 'comida', 0),
    'bar': ('Bar', 'comida', 0),
    'brewery': ('Cervecería', 'comida', 0),
    'lounge': ('Lounge', 'comida', 0),
    'smoothie_juice_bar': ('Jugos', 'comida', 0),
    'food_truck_stand': ('Puesto de comida', 'comida', 0),
    'food_service': ('Comida', 'comida', 0),
    'food_and_drink': ('Comida', 'comida', 0),
    'alcoholic_beverage_venue': ('Bar', 'comida', 0),
    'non_alcoholic_beverage_venue': ('Bebidas', 'comida', 0),
    'winery': ('Vinoteca', 'comida', 0),
    'distillery': ('Destilería', 'comida', 0),
    'dance_club': ('Discoteca', 'ocio', 0),
    'nightlife_venue': ('Vida nocturna', 'ocio', 0),
    'music_venue': ('Música en vivo', 'ocio', 0),
    'food_and_beverage_store': ('Supermercado / tienda', 'compras', 2),
    'convenience_store': ('Tienda', 'compras', 0),
    'farmers_market': ('Mercado', 'compras', 15),
    'shopping_mall': ('Centro comercial', 'compras', 30),
    'department_store': ('Almacén', 'compras', 8),
    'superstore': ('Hipermercado', 'compras', 12),
    'warehouse_club_store': ('Mayorista', 'compras', 8),
    'shopping': ('Tienda', 'compras', 0),
    'specialty_store': ('Tienda', 'compras', 0),
    'fashion_and_apparel_store': ('Ropa', 'compras', 0),
    'hardware_home_and_garden_store': ('Ferretería / hogar', 'compras', 0),
    'electronics_store': ('Electrónica', 'compras', 0),
    'vehicle_parts_store': ('Repuestos', 'compras', 0),
    'pharmacy_and_drug_store': ('Farmacia', 'salud', 3),
    'flowers_and_gifts_store': ('Floristería', 'compras', 0),
    'sporting_goods_store': ('Deportes', 'compras', 0),
    'arts_crafts_and_hobby_store': ('Manualidades', 'compras', 0),
    'books_music_and_video_store': ('Librería', 'compras', 0),
    'animal_and_pet_store': ('Mascotas', 'compras', 0),
    'office_supply_store': ('Papelería', 'compras', 0),
    'personal_care_and_beauty_store': ('Belleza', 'compras', 0),
    'toys_and_games_store': ('Juguetería', 'compras', 0),
    'second_hand_store': ('Segunda mano', 'compras', 0),
    'discount_store': ('Tienda', 'compras', 0),
    'musical_instrument_and_pro_audio_store': ('Instrumentos', 'compras', 0),
    'wholesaler': ('Mayorista', 'compras', 0),
    'supplier_or_distributor': ('Distribuidor', 'servicios', 0),
    'auto_dealer': ('Concesionario', 'compras', 0),
    'vehicle_dealer': ('Concesionario', 'compras', 0),
    'hospital': ('Hospital', 'salud', 25),
    'emergency_or_urgent_care_facility': ('Emergencias', 'salud', 20),
    'health_care': ('Salud', 'salud', 0),
    'dental_clinic': ('Odontología', 'salud', 0),
    'outpatient_care_facility': ('Centro médico', 'salud', 3),
    'primary_care_or_general_clinic': ('Centro de salud', 'salud', 8),
    'specialized_health_care': ('Especialidad médica', 'salud', 0),
    'specialized_medical_facility': ('Centro médico', 'salud', 0),
    'diagnostics_imaging_or_lab_service': ('Laboratorio', 'salud', 0),
    'vision_or_eye_care_clinic': ('Óptica', 'salud', 0),
    'pediatric_clinic': ('Pediatría', 'salud', 0),
    'reproductive_perinatal_and_womens_care': ('Ginecología', 'salud', 0),
    'physical_medicine_and_rehabilitation': ('Rehabilitación', 'salud', 0),
    'behavioral_or_mental_health_clinic': ('Psicología', 'salud', 0),
    'surgery': ('Cirugía', 'salud', 0),
    'medical_service': ('Servicio médico', 'salud', 0),
    'complementary_and_alternative_medicine': ('Medicina alternativa', 'salud', 0),
    'senior_living_facility': ('Casa de reposo', 'salud', 0),
    'college_university': ('Universidad', 'educacion', 25),
    'campus_building': ('Campus', 'educacion', 10),
    'research_institute': ('Instituto', 'educacion', 5),
    'place_of_learning': ('Educación', 'educacion', 3),
    'education': ('Educación', 'educacion', 3),
    'educational_service': ('Educación', 'educacion', 0),
    'educational_facility': ('Educación', 'educacion', 0),
    'specialty_school': ('Academia', 'educacion', 0),
    'high_school': ('Colegio', 'educacion', 8),
    'middle_school': ('Colegio', 'educacion', 6),
    'elementary_school': ('Escuela', 'educacion', 6),
    'preschool': ('Guardería', 'educacion', 0),
    'tutoring_service': ('Tutorías', 'educacion', 0),
    'library': ('Biblioteca', 'cultura', 12),
    'airport': ('Aeropuerto', 'transporte', 30),
    'air_transport_facility_or_service': ('Aeropuerto', 'transporte', 10),
    'train_station': ('Estación', 'transporte', 20),
    'public_transit_facility_or_service': ('Transporte público', 'transporte', 15),
    'travel_and_transportation': ('Transporte', 'transporte', 0),
    'parking': ('Parqueadero', 'transporte', 5),
    'gas_station': ('Gasolinera', 'transporte', 5),
    'fueling_station': ('Gasolinera', 'transporte', 5),
    'taxi_or_ride_share_service': ('Taxis', 'transporte', 0),
    'travel_service': ('Agencia de viajes', 'servicios', 0),
    'bridge': ('Puente', 'transporte', 5),
    'hotel': ('Hotel', 'hospedaje', 5),
    'lodging': ('Hospedaje', 'hospedaje', 0),
    'bed_and_breakfast': ('Hostal', 'hospedaje', 0),
    'private_lodging': ('Hospedaje', 'hospedaje', 0),
    'resort': ('Resort', 'hospedaje', 0),
    'campground': ('Camping', 'hospedaje', 0),
    'historic_site': ('Sitio histórico', 'cultura', 10),
    'museum': ('Museo', 'cultura', 20),
    'art_gallery': ('Galería', 'cultura', 5),
    'cultural_center': ('Centro cultural', 'cultura', 15),
    'theatre_venue': ('Teatro', 'cultura', 15),
    'performing_arts_venue': ('Teatro', 'cultura', 10),
    'movie_theater': ('Cine', 'ocio', 15),
    'monument': ('Monumento', 'cultura', 12),
    'sculpture_statue': ('Monumento', 'cultura', 5),
    'street_art': ('Arte urbano', 'cultura', 0),
    'planetarium': ('Planetario', 'cultura', 10),
    'science_attraction': ('Museo', 'cultura', 10),
    'arts_and_entertainment': ('Entretenimiento', 'ocio', 0),
    'event_venue': ('Eventos', 'ocio', 5),
    'event_or_party_service': ('Eventos', 'servicios', 0),
    'amusement_park': ('Parque de diversiones', 'ocio', 15),
    'amusement_attraction': ('Atracción', 'ocio', 5),
    'arcade': ('Juegos', 'ocio', 0),
    'gaming_venue': ('Juegos', 'ocio', 0),
    'comedy_club': ('Comedia', 'ocio', 0),
    'zoo': ('Zoológico', 'naturaleza', 15),
    'aquarium': ('Acuario', 'ocio', 10),
    'animal_attraction': ('Animales', 'naturaleza', 5),
    'park': ('Parque', 'naturaleza', 20),
    'dog_park': ('Parque', 'naturaleza', 5),
    'playground': ('Juegos infantiles', 'naturaleza', 5),
    'garden': ('Jardín', 'naturaleza', 8),
    'public_plaza': ('Plaza', 'cultura', 20),
    'public_fountain': ('Pileta', 'cultura', 0),
    'national_park': ('Parque nacional', 'naturaleza', 15),
    'nature_reserve': ('Reserva', 'naturaleza', 10),
    'recreational_trail_or_path': ('Sendero', 'naturaleza', 5),
    'mountain': ('Montaña', 'naturaleza', 10),
    'river': ('Río', 'naturaleza', 0),
    'lake': ('Laguna', 'naturaleza', 5),
    'waterfall': ('Cascada', 'naturaleza', 8),
    'forest': ('Bosque', 'naturaleza', 5),
    'beach': ('Playa', 'naturaleza', 0),
    'land_feature': ('Lugar', 'naturaleza', 0),
    'geographic_entities': ('Lugar', 'naturaleza', 0),
    'farm': ('Granja', 'naturaleza', 0),
    'stadium_arena': ('Estadio', 'deporte', 25),
    'sport_or_fitness_facility': ('Deporte', 'deporte', 3),
    'sports_and_recreation': ('Deporte', 'deporte', 0),
    'sport_field': ('Cancha', 'deporte', 3),
    'sport_court': ('Cancha', 'deporte', 3),
    'sport_or_recreation_club': ('Club', 'deporte', 3),
    'sport_league': ('Liga deportiva', 'deporte', 0),
    'sport_team': ('Equipo', 'deporte', 0),
    'swimming_pool': ('Piscina', 'deporte', 8),
    'gym': ('Gimnasio', 'deporte', 0),
    'fitness_studio': ('Gimnasio', 'deporte', 0),
    'skating_rink': ('Patinaje', 'deporte', 3),
    'skate_park': ('Skatepark', 'deporte', 3),
    'golf_course': ('Golf', 'deporte', 5),
    'government_office': ('Oficina pública', 'gobierno', 10),
    'government_department': ('Oficina pública', 'gobierno', 10),
    'community_and_government': ('Institución', 'gobierno', 5),
    'courthouse': ('Juzgado', 'gobierno', 10),
    'police_station': ('Policía', 'gobierno', 12),
    'fire_station': ('Bomberos', 'gobierno', 10),
    'embassy': ('Embajada', 'gobierno', 10),
    'military_site': ('Militar', 'gobierno', 0),
    'jail_or_prison': ('Centro de rehabilitación', 'gobierno', 0),
    'community_center': ('Casa comunal', 'gobierno', 8),
    'social_or_community_service': ('Servicio social', 'gobierno', 0),
    'civic_organization': ('Organización', 'gobierno', 0),
    'public_utility': ('Servicio público', 'gobierno', 5),
    'water_utility_provider': ('Agua potable', 'gobierno', 5),
    'electric_utility_provider': ('Empresa eléctrica', 'gobierno', 5),
    'public_restroom': ('Baño público', 'servicios', 0),
    'christian_place_of_worship': ('Iglesia', 'culto', 3),
    'religious_organization': ('Iglesia', 'culto', 0),
    'hindu_place_of_worship': ('Templo', 'culto', 0),
    'muslim_place_of_worship': ('Mezquita', 'culto', 0),
    'buddhist_place_of_worship': ('Templo', 'culto', 0),
    'bank_or_credit_union': ('Banco', 'servicios', 5),
    'atm': ('Cajero', 'servicios', 0),
    'financial_service': ('Financiera', 'servicios', 0),
    'automotive_service': ('Taller automotriz', 'servicios', 0),
    'vehicle_service': ('Taller automotriz', 'servicios', 0),
    'personal_or_beauty_service': ('Peluquería / belleza', 'servicios', 0),
    'wellness_service': ('Bienestar', 'servicios', 0),
    'laundry_service': ('Lavandería', 'servicios', 0),
    'animal_or_pet_service': ('Veterinaria', 'servicios', 0),
    'professional_service': ('Servicios', 'servicios', 0),
    'corporate_or_business_office': ('Oficina', 'servicios', 0),
    'real_estate_service': ('Inmobiliaria', 'servicios', 0),
    'attorney_or_law_firm': ('Abogados', 'servicios', 0),
    'legal_service': ('Abogados', 'servicios', 0),
    'printing_service': ('Imprenta', 'servicios', 0),
    'telecommunications_service': ('Telecomunicaciones', 'servicios', 0),
    'shipping_or_delivery_service': ('Envíos', 'servicios', 0),
    'storage_facility': ('Bodega', 'servicios', 0),
    'rental_service': ('Alquiler', 'servicios', 0),
}

# Finer taxonomy.primary labels (what riders actually type: "pizzeria").
SUBS = {
    'pizza_restaurant': 'Pizzería', 'seafood_restaurant': 'Mariscos',
    'ice_cream_shop': 'Heladería', 'bakery': 'Panadería',
    'ecuadorian_restaurant': 'Comida ecuatoriana', 'burger_restaurant': 'Hamburguesas',
    'chicken_restaurant': 'Pollo', 'mexican_restaurant': 'Comida mexicana',
    'barbecue_restaurant': 'Parrillada', 'italian_restaurant': 'Comida italiana',
    'chinese_restaurant': 'Chifa', 'sushi_restaurant': 'Sushi',
    'japanese_restaurant': 'Comida japonesa', 'grocery_store': 'Abarrotes',
    'liquor_store': 'Licorería', 'steakhouse': 'Carnes',
    'breakfast_and_brunch_restaurant': 'Desayunos', 'vegetarian_restaurant': 'Vegetariano',
    'dessert_shop': 'Postres', 'sandwich_shop': 'Sánduches',
    'peruvian_restaurant': 'Comida peruana', 'butcher_shop': 'Carnicería',
    'bar_and_grill_restaurant': 'Bar y parrilla', 'chocolatier': 'Chocolatería',
    'colombian_restaurant': 'Comida colombiana', 'argentine_restaurant': 'Comida argentina',
    'korean_restaurant': 'Comida coreana',
}

# Overture's airport entries in Quito are scattered kilometres apart (one
# even carries a Santiago address); the curated file has the real one.
SKIP = {'airport', 'air_transport_facility_or_service'}

# Overture's top level, for the long tail of categories not listed above.
GROUPS = {
    'food_and_drink': ('Comida', 'comida'),
    'shopping': ('Tienda', 'compras'),
    'health_care': ('Salud', 'salud'),
    'education': ('Educación', 'educacion'),
    'travel_and_transportation': ('Transporte', 'transporte'),
    'lodging': ('Hospedaje', 'hospedaje'),
    'cultural_and_historic': ('Cultura', 'cultura'),
    'arts_and_entertainment': ('Entretenimiento', 'ocio'),
    'sports_and_recreation': ('Deporte', 'deporte'),
    'community_and_government': ('Institución', 'gobierno'),
    'geographic_entities': ('Lugar', 'naturaleza'),
    'lifestyle_services': ('Servicios', 'servicios'),
    'services_and_business': ('Servicios', 'servicios'),
}


def fetch(work, release):
    import duckdb
    src = f's3://overturemaps-us-west-2/release/{release}/theme=places/type=place/*'
    con = duckdb.connect()
    con.execute("INSTALL httpfs; LOAD httpfs; SET s3_region='us-west-2';")
    con.execute(f"""
      COPY (SELECT * FROM read_parquet('{src}', hive_partitioning=1)
            WHERE bbox.xmin BETWEEN {W} AND {E} AND bbox.ymin BETWEEN {S} AND {N})
      TO '{work}/quito_places.parquet' (FORMAT PARQUET)""")
    print('fetched', release)


def norm(s):
    s = unicodedata.normalize('NFKD', s.lower())
    s = ''.join(c for c in s if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()


# The city at the end says nothing, unless it is the street: "Iñaquito", "Calle Quito".
_JUNK = re.compile(r'\b\d{7,}\b|\b170\d{3}\b|(?:,|(?<!\bav\.)(?<!\bavenida)(?<!\bcalle)(?<!\by)\s)\s*Quito\b(?=\s*(?:[,.\-/(]|\d{4}|ecuador|pichincha|$)).*$'
                   r'|(?:,\s*|\s-\s*|(?<=Quito) )Ecuador\b.*$', re.I)


# What is left of "Norte de Quito" says nothing.
_NOWHERE = {'norte', 'sur', 'centro', 'centro norte', 'distrito metropolitano', 'ciudad', 'provincia'}

_LINK = re.compile(r'https?:\S+|www\.\S+|\S*goo\.gl\S*|\b[23456789CFGHJMPQRVWX]{4}\+[23456789CFGHJMPQRVWX]{2,3}\b')


def clean_address(a, name=''):
    """The address in one line, as a person would write it.

    >>> clean_address('Av. Otova Nan, y y Nusta'), clean_address('García Moreno y y')
    ('Av. Otova Nan y Nusta', 'García Moreno')
    >>> clean_address('Huigra y Av. Ajaví S15-162 y, S15-162 y')
    'Huigra y Av. Ajaví S15-162'
    >>> clean_address('CALLE CARAN Y 9 DE AGOSTO'), clean_address('AV. ILALO SN Y TUCANES PB')
    ('Calle Caran y 9 de Agosto', 'Av. Ilalo y Tucanes PB')
    >>> clean_address('E3I y Y'), clean_address('Av. Portugal y e Iñaquito')
    ('E3I', 'Av. Portugal e Iñaquito')
    >>> clean_address('https://maps.app.goo.gl/abc?g_st=aw'), clean_address('Shyris N36-120, Quito, Ecuador')
    ('', 'Shyris N36-120')
    >>> clean_address('Japón y Calle Quito'), clean_address('Colón y Bolívar 132 Quito 170150')
    ('Japón y Calle Quito', 'Colón y Bolívar 132')
    >>> clean_address('Av. Francisco de Orellana e'), clean_address('Av. Maldonado y Km10')
    ('Av. Francisco de Orellana', 'Av. Maldonado, km 10')
    >>> clean_address('Calle Guagrahuma S/N, San José'), clean_address('De Los Mortiños y Av. Eloy Alfaro Esq.')
    ('Calle Guagrahuma, San José', 'De Los Mortiños y Av. Eloy Alfaro')
    >>> clean_address('Norte de Quito'), clean_address('Distrito Metropolitano de Quito, Ecuador')
    ('', '')
    >>> clean_address('Implantologìa y Río Sucumbìos'), clean_address('Av. Colón y Av. 10 de Agosto Oe1-42 y')
    ('Implantología y Río Sucumbíos', 'Av. Colón y Av. 10 de Agosto Oe1-42')
    """
    if not a:
        return ''
    a = _JUNK.sub('', tidy(_LINK.sub('', a))).translate(streets.ACUTE)
    if not re.search('[a-z]{2}', a):
        a = shouted(a)
    a = re.sub(r'\b[sS][/.]?[nN]\b\.?(?=[\s,]|$)', '', a)
    a = re.sub(r',?(?:\s+[yY])?\s+[kK][mM]\.?\s*(\d)', r', km \1', a)
    a = re.sub(r'(?:,?\s+[yYeE]\b)+(,?\s+[yYeE])(?=\s|,|$)', r'\1', a)
    parts = []
    for part in re.split(r'\s*,\s*', a):
        part = re.sub(r'(?:(?:^|\s+)(?:[yY]|e|de|del|[eE]sq|[eE]squina))+$', '', part.strip(' .;-'))
        if part.lower() in _NOWHERE:
            continue
        # "Ajaví S15-162, S15-162": said already.
        if part and not any(f' {norm(part)} ' in f' {norm(p)} ' for p in parts):
            parts.append(part)
    a = re.sub(r', (?=[ye] )', ' ', ', '.join(parts))
    a = re.sub(r'\s{2,}', ' ', a).strip(' ,;-')
    if norm(a) == norm(name) or len(a) < 3:
        return ''
    return a if len(a) <= 64 else a[:61].rstrip(' ,') + '…'


def shouted(a):
    """"AV COLON Y VERSALLES" in a normal voice. Codes of doors stay."""
    low = {'y', 'e', 'de', 'del', 'la', 'las', 'los', 'el', 'a', 'al', 'en', 'entre', 'esquina', 'con', 'junto', 'frente'}
    words = re.split(r'(\W+)', a)
    return ''.join(
        w if not w.isalpha() or w in ('II', 'III', 'IV', 'PB', 'CC')
        else w.lower() if w.lower() in low and i else w.capitalize()
        for i, w in enumerate(words))


# What the first words of a name say goes before the category that comes with
# it: there are banks filed as pharmacies and new buildings filed as "historic
# sites". Only what leaves no doubt. The last column is the category it takes
# over from, when it is not any.
_SAYS = [(re.compile(rx, re.I), what, over) for rx, what, over in (
    (r'mercado (?!libre|negro|digital|central inmob)', ('Mercado', 'compras', 6), 'Abarrotes|Tienda|Servicios|Lugar|Centro comercial|Supermercado.*'),
    (r'banco (?!de (alimentos|sangre|leche))', ('Banco', 'servicios', 5), 'Farmacia|Inmobiliaria|Telecomunicaciones|Servicios|Lugar|Financiera|Oficina'),
    (r'farmacias? (?!veterin)', ('Farmacia', 'salud', 3), None),
    (r'(unidad educativa|colegio (?!de|m[eé]dico|profesional|cl[uú]b))', ('Colegio', 'educacion', 5), 'Educación|Escuela|Lugar|Academia|Universidad|Entretenimiento|Servicio social|Servicios'),
    (r'[oó]pticas? ', ('Óptica', 'salud', 0), None),
    (r'notar[ií]a ', ('Notaría', 'gobierno', 2), None),
    (r'(papeler[ií]a|librer[ií]a) ', ('Papelería', 'compras', 0), 'Lugar|Tienda|Servicios|Ferretería.*|Electrónica|Mayorista'),
    (r'(edificio|edif\.|torres? |multifamiliar|condominio)', ('Edificio', 'servicios', 4), 'Sitio histórico|Eventos|Inmobiliaria|Lugar|Hospedaje|Oficina|Servicios'),
    (r'(centro comercial|c\.?c\.?|mall|multiplaza|plaza comercial) ', ('Centro comercial', 'compras', 10),
     'Deporte|Eventos|Hospedaje|Inmobiliaria|Lugar|Manualidades|Oficina|Oficina pública|Ropa|Servicios|Tienda|Ferretería.*|Comida.*'),
    (r'plaza (?!de |del |belmonte|benalc)', ('Centro comercial', 'compras', 6), 'Deporte|Inmobiliaria|Lugar|Oficina pública'),
    (r'(?!consejo|quito bowling).* plaza$', ('Edificio', 'servicios', 4), 'Inmobiliaria|Lugar|Oficina pública'),
    (r'(conjunto|urbanizaci[oó]n|urb\.|residencial )', ('Conjunto residencial', 'barrio', 4), 'Sitio histórico|Eventos|Inmobiliaria|Lugar|Hospedaje|Servicios'),
)]
# The places filed as historic that are.
_HERITAGE = re.compile(r'\b(arco|calle|palacio|monasterio|convento|monument\w*|iglesia|capilla|cruz|cruces|templo|ruinas|museo|hacienda|misi[oó]n|cerro|volc[aá]n'
                       r'|casona|casa|mirador|panecillo|cascada|centro hist[oó]rico|pucar[aá]|teatro|plaza (?:grande|de)|catequill\w*|biblioteca|churo)\b', re.I)


def by_name(name, label, group, boost):
    """The category of a place, once its name has had a say.

    >>> by_name('Banco Pichincha', 'Farmacia', 'salud', 3)
    ('Banco', 'servicios', 5)
    >>> by_name('Edificio Zoe', 'Sitio histórico', 'cultura', 10), by_name('HE Parc', 'Sitio histórico', 'cultura', 10)
    (('Edificio', 'servicios', 4), ('Lugar', 'servicios', 0))
    >>> by_name('Palacio de Carondelet', 'Sitio histórico', 'cultura', 10)
    ('Sitio histórico', 'cultura', 10)
    >>> by_name('Colegio de Abogados', 'Servicios', 'servicios', 0), by_name('Mercado 1986', 'Restaurante', 'comida', 0)
    (('Servicios', 'servicios', 0), ('Restaurante', 'comida', 0))
    >>> by_name('Plaza Pampite', 'Inmobiliaria', 'servicios', 0), by_name('Plaza de los Rituales', 'Parque', 'naturaleza', 5)
    (('Centro comercial', 'compras', 6), ('Parque', 'naturaleza', 5))
    """
    for rx, what, over in _SAYS:
        if rx.match(name) and (over is None or re.fullmatch(over, label)):
            return what
    if label == 'Sitio histórico' and not _HERITAGE.search(name):
        return ('Lugar', 'servicios', 0)
    return label, group, boost


# "Edificio Citimed, piso 3", "C.C. Unicornio local 12": the buildings that the
# addresses of many businesses name, and that are in no list.
_BUILDING = re.compile(
    r'\b(edificio|ed(?:if?)?\.|edif|torres?(?= de| del)|c\.? ?c\.?|centro comercial|plaza comercial|centro empresarial|conjunto|urbanizaci[oó]n|urb\.)'
    r'\s+(?:"|“)?([^,;()\-/|"”]{3,45})', re.I)
_INSIDE = re.compile(
    r'[.,]?\s+(?:(?:piso ?\d*|penthouse|ofic?|oficina|of|locale?s?|loc|planta|pb|p\.b|nivel|suites?|dpto|dep|departamento|depto|bloque|torre (?:[a-d]|\d)|entre|esq\w*'
    r'|y|e|frente|junto|diagonal|consult\w*|\d\w* piso|(?:primer|segundo|tercer|cuarto|quinto)\w* piso|subsuelo|casa|lote|sector|int|interior|mezzanine'
    r'|etapa|acceso|pasillo|av|avenida|calle|isla|stand|quito|no|nro|numero|p ?\d+|n[°º.]?\s?\d\w*)\b|#).*$', re.I)
# What is left of an address that named no building.
_NOTHING = re.compile(r'^(clinica|parque|diagnostico|profesional\w*|central|mall|megamaxi|supermaxi|matriz|nuevo|principal|de los?|de las?|del|el|la|los|las'
                      r'|centro( comercial| medico)?|torres?|comercial|propio|blanco|azul|esquinero|municipal|medico|artesanal|piso|planta)$')
_KIND = {'c': 'Centro Comercial', 'p': 'Plaza Comercial', 't': 'Torres'}


def building(address, numbered=False):
    """The building an address names, or None. With [numbered], only if its name
    ends in a number, which could also be the door: whoever asks has to see that
    several businesses say the same one.

    >>> building('Av. Amazonas y NNUU, Edif. Puerta del Sol piso 3')
    'Edificio Puerta del Sol'
    >>> building('C.C. Unicornio local 12'), building('Edificio la Previsora Of. 402'), building('Colón y Amazonas, Ed. España')
    ('Centro Comercial Unicornio', 'Edificio La Previsora', 'Edificio España')
    >>> building('CC y Av. Naciones Unidas'), building('Torre 2, Av. Colón')
    (None, None)
    >>> building('Colón y Reina Victoria, Edificio Antisana 1 Of 402'), building('Edificio Antisana 1 Of 402', numbered=True)
    ('Edificio Antisana', 'Edificio Antisana 1')
    >>> building('Edif. Unicornio II, piso 2', numbered=True), building('Edificio España piso 2', numbered=True)
    ('Edificio Unicornio II', None)
    """
    m = _BUILDING.search(address or '')
    if not m:
        return None
    name = _INSIDE.sub('', ' ' + m[2]).strip(' .')
    number = re.search(r'\s+(\d{1,4}|I{1,3}|IV)$', name)
    if numbered and not number:
        return None
    number = number[0] if number and numbered else ''
    name = re.sub(r'\s+([a-z]?\d[\w\-]*|I{1,3}|IV)$', '', name)
    if len(norm(name)) < 3 or _NOTHING.match(norm(name)) or re.match(r'(y|local|este|oeste|norte|plaza|n\d|\d)\b', norm(name)):
        return None
    what = m[1].lower()
    kind = 'Centro Empresarial' if what.startswith('centro e') else 'Conjunto' if what.startswith('conj') else \
        'Urbanización' if what.startswith('urb') else _KIND.get(what[0], 'Edificio')
    if re.match(r'(torres?|centro|plaza|edificio|conjunto|mall) ', norm(name)):
        kind = ''  # "Edificio Torre Colón"
    return clean_name(f'{kind} {clean_name(name[0].upper() + name[1:])}'.strip()) + number


_ROMAN = {'i': '1', 'ii': '2', 'iii': '3', 'iv': '4'}


def middle(points):
    """The middle one, not the average: one wrong address does not move it."""
    lats, lngs = sorted(p[0] for p in points), sorted(p[1] for p in points)
    return lats[len(lats) // 2], lngs[len(lngs) // 2]


def corner(corners, address, lat, lng, confirmed=()):
    """Where [address] says, when it is far from ([lat], [lng]) and there is no
    doubt about the corner; True when the address only says that it is not here;
    None when it has nothing to object."""
    found = corners.of(address) if address else []
    if not found or min(streets.dist(streets.xy((lat, lng)), c) for c in found) < TOO_FAR:
        return None
    if any(apart(p, (lat, lng)) < 300 for p in confirmed):
        return None
    if at := corners.only(address):
        return at[1] / streets.KY, at[0] / streets.KX
    return True


def buildings(rows, placed):
    """(name, lat, lng, businesses) of the buildings that at least
    MIN_BUSINESSES agree on, and that [placed] does not have yet."""
    numbered, named = {}, {}
    for address, lat, lng in rows:
        if name := building(address, numbered=True):
            numbered.setdefault(_with_number(name), []).append((name, lat, lng))
    # "Unicornio II" is a building; "Edificio España 4", said once, a door.
    numbered = {k for k, said in numbered.items() if len(said) > MIN_BUSINESSES or len(said) == MIN_BUSINESSES and re.search(r' ([IV]+|\d{3,4})$', said[0][0])}
    for address, lat, lng in rows:
        if (name := building(address, numbered=True)) and (key := _with_number(name)) in numbered:
            named.setdefault(key, []).append((name, lat, lng))
        elif name := building(address):
            named.setdefault(only(name), []).append((name, lat, lng))
    found = []
    for key, said in sorted(named.items(), key=lambda i: -len(i[1])):
        near = _together(said)
        if len(near) < len(said) / 2.5 or len(near) < MIN_BUSINESSES:
            # Many on the same block, none of them on the building.
            wider = _together(said, 250)
            near = wider if len(wider) >= 2 * MIN_BUSINESSES and len(wider) >= len(said) * 0.6 else near
        if len(near) < MIN_BUSINESSES or len(near) < len(said) / 2.5:
            continue  # two people do not make a building, nor do businesses all over the city
        lat, lng = middle([s[1:] for s in near])
        if any(apart(p, (lat, lng)) < 400 for p in placed.get(key, [])):
            continue
        # "Fortune Plaza" and "Fortune Plaza Business Center" are one; "Plus 1"
        # and "Plus 2", two.
        if any(apart(p, (lat, lng)) < 150 and (set(k.split()) <= set(key.split()) or set(key.split()) <= set(k.split()))
               and not (key in numbered and len(said) > MIN_BUSINESSES and k not in numbered) for k, p in found):
            continue
        found.append((key, (lat, lng)))
        # The spelling most of them use; of those, the one with accents.
        votes = Counter(s[0] for s in near)
        yield max(votes, key=lambda n: (votes[n], n != unidecoded(n), n)), lat, lng, len(near)


def _together(said, reach=120):
    """Those of [said] that are around the same point."""
    lat, lng = middle([s[1:] for s in said])
    return [s for s in said if apart(s[1:], (lat, lng)) < reach]


def _with_number(name):
    """"Edificio Antisana I" and "Antisana 1" -> "antisana 1"."""
    words = only(name).split()
    return ' '.join([*words[:-1], _ROMAN.get(words[-1], words[-1])])


def only(name):
    """"CC El Recreo", "Centro Comercial Recreo" -> "recreo"."""
    name = re.sub(r'^((edificio|centro comercial|c c|plaza comercial|centro empresarial|conjunto|residencial|habitacional|urbanizacion|el|la|los|las|de|del) )+(?=\S)',
                  '', norm(name))
    return re.sub(r' (shopping|mall|plaza)$', '', name)


def unidecoded(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s) if not unicodedata.combining(c))


def apart(a, b):
    return math.hypot((a[0] - b[0]) * 110574, (a[1] - b[1]) * 111320)


def build(parquet, network, alone=False):
    import duckdb
    corners, towns = Corners(network), Towns(network)
    con = duckdb.connect()
    rows = con.execute(f"""
      SELECT names.primary, basic_category, taxonomy.hierarchy[1], confidence,
             taxonomy.primary,
             bbox.ymin, bbox.xmin, addresses[1].freeform, brand.names.primary,
             operating_status, id
      FROM read_parquet('{parquet}')
      WHERE confidence >= {MIN_CONFIDENCE} AND names.primary IS NOT NULL
        AND coalesce(operating_status, 'open') = 'open'
      ORDER BY confidence DESC""").fetchall()

    labels, groups = [], []
    cat_index = {}

    def cat_of(name, basic, top, sub):
        if sub in SUBS and basic in CATS:
            label, group, boost = SUBS[sub], CATS[basic][1], CATS[basic][2]
        elif basic in CATS:
            label, group, boost = CATS[basic]
        else:
            label, group = GROUPS.get(top, ('Lugar', 'servicios'))
            boost = 0
        label, group, boost = by_name(name, label, group, boost)
        key = (label, group)
        if key not in cat_index:
            cat_index[key] = len(labels)
            labels.append(label)
            groups.append(group)
        return cat_index[key], boost

    # The names OpenStreetMap has, to know which place is already right.
    placed = {}
    for file in ('known_uio.json', *([] if alone else ['sites_uio.json'])):
        for p in json.loads((DATA / file).read_text(encoding='utf-8'))['places']:
            for name in (p[0], *p[6:]):
                if name:
                    placed.setdefault(only(name), []).append((p[2] / 1e5, p[3] / 1e5))

    seen, known = set(), Known()
    out, moved, wrong = [], [], Counter()
    for name, basic, top, conf, sub, lat, lng, addr, brand, _, _ in rows:
        if basic in SKIP:
            continue
        said, name = name, clean_name(name)
        if len(name) < 2 or len(name) > 70 or known.area(said, name):
            continue
        key = same_place(name, lat, lng)
        if key in seen:
            continue
        seen.add(key)
        ci, boost = cat_of(name, basic, top, sub)
        prior = min(round(conf * 60) + boost + (8 if brand else 0), 100)
        address = clean_address(addr, name)
        place = [name, ci, round(lat * 1e5), round(lng * 1e5), address, prior]
        at = corner(corners, address, lat, lng, placed.get(only(name), ()))
        if at:
            wrong[place[2], place[3]] += 1
        if at is True:
            place[5] = max(prior - 30, 1)
        elif at:
            moved.append([name, ci, round(at[0] * 1e5), round(at[1] * 1e5), address, prior])
            continue
        out.append(place)

    # Where the sources pile up what they could not find: too many on one point,
    # or several whose own addresses are elsewhere.
    on_point = Counter((r[2], r[3]) for r in out) + wrong
    out = [r for r in out if on_point[r[2], r[3]] < MAX_ON_A_POINT and not wrong[r[2], r[3]] > on_point[r[2], r[3]] / 4 > 1]
    here = {}
    for r in out:
        here.setdefault(norm(r[0]), []).append((r[2] / 1e5, r[3] / 1e5))
    for r in moved:
        at = r[2] / 1e5, r[3] / 1e5
        if all(apart(p, at) > 400 for p in here.get(norm(r[0]), ())):
            here.setdefault(norm(r[0]), []).append(at)
            out.append(r)
    print(f'{len(moved)} were far from their own corner')

    # Any business counts here, also the doubtful ones: a shop may have closed,
    # but the building of its address is still there. A doubtful "Edificio
    # Arbat" is one more that says so.
    for r in out:
        placed.setdefault(only(r[0]), []).append((r[2] / 1e5, r[3] / 1e5))
    said = con.execute(f"""
      SELECT addresses[1].freeform, bbox.ymin, bbox.xmin FROM read_parquet('{parquet}')
      WHERE addresses[1].freeform IS NOT NULL AND coalesce(operating_status, 'open') = 'open'
      UNION ALL SELECT names.primary, bbox.ymin, bbox.xmin FROM read_parquet('{parquet}')
      WHERE confidence < {MIN_CONFIDENCE} AND coalesce(operating_status, 'open') = 'open'
      ORDER BY 2, 3, 1""").fetchall()
    said = [(a, *(at if isinstance(at := corner(corners, clean_address(a), lat, lng), tuple) else (lat, lng)))
            for a, lat, lng in said if building(a)]
    for name, lat, lng, n in buildings(said, placed):
        key = (('Centro comercial', 'compras') if name.startswith(('Centro Comercial', 'Plaza Comercial'))
               else ('Conjunto residencial', 'barrio') if name.startswith(('Conjunto', 'Urbanización')) else ('Edificio', 'servicios'))
        if key not in cat_index:
            cat_index[key] = len(labels)
            labels.append(key[0])
            groups.append(key[1])
        out.append([name, cat_index[key], round(lat * 1e5), round(lng * 1e5), '', min(40 + 2 * n, 72)])
    for r in out:
        r[4] = towns.address(r[4], r[2] / 1e5, r[3] / 1e5, r[0])

    out = [r for r in out if not known.elsewhere(r[0], r[2] / 1e5, r[3] / 1e5)]

    data = {
        'version': parquet_release(parquet),
        'attribution': 'Overture Maps Foundation (CDLA Permissive 2.0 / Apache 2.0); '
                       'incluye datos de Meta, Microsoft y Foursquare. '
                       'Esquinas y parroquias de © colaboradores de OpenStreetMap (ODbL)',
        'columns': ['name', 'category', 'lat_e5', 'lng_e5', 'address', 'prior'],
        'categories': labels,
        'groups': groups,
        'places': out,
    }
    write(data)


# Of these there is only one with each name once the city knows it, and how far from its point one may
# still be inside it. Churches, clinics, universities and offices do have others.
ONE_OF_A_KIND = {
    **dict.fromkeys(('Hospital', 'Plaza', 'Estadio', 'Centro comercial', 'Centro de convenciones', 'Teleférico',
                     'Jardín botánico', 'Mirador', 'Monumento', 'Museo', 'Zoológico'), 700),
    **dict.fromkeys(('Parque', 'Lugar turístico', 'Reserva'), 2000),
}

FAMOUS = 64  # two neighbourhoods may each have an Estadio Bellavista


class Known:
    """The places of known_uio.json, which say where the famous ones really are."""

    def __init__(self):
        data = json.loads((DATA / 'known_uio.json').read_text(encoding='utf-8'))
        self.unique, self.areas = {}, set()
        for name, kind, lat, lng, fame, _, *also in data['places']:
            what, group = data['kinds'][kind]
            if group == 'barrio':
                self.areas |= {norm(n) for n in (name, *also)}
            if what in ONE_OF_A_KIND and fame >= FAMOUS:
                for n in (name, *also):
                    self.unique.setdefault(self._key(n), []).append(((lat / 1e5, lng / 1e5), ONE_OF_A_KIND[what]))

    @staticmethod
    def _key(name):
        """
        >>> Known._key('Plaza de San Francisco'), Known._key('Estadio Atahualpa de Quito')
        ('plaza san francisco', 'estadio atahualpa')
        """
        return ' '.join(w for w in re.sub(r' quito$', '', norm(name)).split() if w not in ('de', 'del'))

    def area(self, said, name):
        """Whether a whole neighbourhood is listed as if it were a business, as
        in "La Mariscal-Quito, Ecuador", which stays in "La Mariscal"."""
        return norm(said) != norm(name) and norm(name) in self.areas

    def elsewhere(self, name, lat, lng):
        """Whether it is a listing of a famous place, put far away from it: a
        hospital or the Plaza Grande kilometres from where they are."""
        real = self.unique.get(self._key(name), ())
        return bool(real) and all(apart(p, (lat, lng)) > far for p, far in real)


def same_place(name, lat, lng):
    """Same name within ~55 m: one place listed twice (keeps the best)."""
    return norm(name), round(lat / 0.0005), round(lng / 0.0005)


def clean():
    data = json.loads(OUT.read_text(encoding='utf-8'))
    seen, places = set(), []
    for name, cat, lat, lng, address, prior in data['places']:
        name = clean_name(name)
        key = same_place(name, lat / 1e5, lng / 1e5)
        if key in seen:
            continue
        seen.add(key)
        if norm(address) == norm(name):
            address = ''
        places.append([name, cat, lat, lng, address, prior])
    write(data | {'places': places})


def write(data):
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')),
                   encoding='utf-8')
    print(f"{len(data['places'])} places, {len(data['categories'])} categories, "
          f'{OUT.stat().st_size / 1e6:.1f} MB -> {OUT.relative_to(ROOT)}')


def parquet_release(parquet):
    m = re.search(r'\d{4}-\d{2}-\d{2}\.\d+', str(parquet))
    return m.group(0) if m else DEFAULT_RELEASE


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'fetch':
        fetch(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else DEFAULT_RELEASE)
    elif cmd == 'build':
        build(sys.argv[2], sys.argv[3], alone=sys.argv[4:] == ['alone'])
    elif cmd == 'clean':
        clean()
    else:
        sys.exit(__doc__)
