"""Builds ../mobile/assets/data/places_uio.json: Quito's points of interest for search.

Source: Overture Maps Places (CDLA Permissive 2.0 / Apache 2.0), monthly
release on the public AWS bucket. Hand-checked 2026 openings found in the
news come from places_curated_uio.json and are merged on top.

Refresh (about once a month, when Overture publishes a release):

    python -m pip install --user duckdb
    python -P tools/build_places.py fetch  <work_dir>  [release]
    python -P tools/build_places.py build  <work_dir>/quito_places.parquet

After a change in place_names.py, without downloading anything again:

    python tools/build_places.py clean

`fetch` reads only Quito's bounding box from the remote Parquet (about
100 MB of transfer, ~10 min) and stores it locally; `build` filters,
translates the categories to Spanish, deduplicates and writes the compact
asset (columns, coordinates as 1e-5 integers) the app indexes on launch.
"""
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from place_names import clean_name, tidy  # noqa: E402

# The app's repository, cloned next to this one.
ROOT = Path(__file__).resolve().parents[2] / 'mobile'
OUT = ROOT / 'assets' / 'data' / 'places_uio.json'
CURATED = ROOT / 'assets' / 'data' / 'places_curated_uio.json'

DEFAULT_RELEASE = '2026-11-18.0'
# lib/core/geo/quito_bounds.dart
W, S, E, N = -78.62, -0.43, -78.26, 0.05

# Overture's own existence score; below it most entries are stale pages.
MIN_CONFIDENCE = 0.6

# So many businesses on one exact point are not there: it is where Overture's
# sources put an address in Quito that they could not find.
MAX_ON_A_POINT = 20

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


_JUNK = re.compile(r'\b\d{7,}\b|\b170\d{3}\b|,?\s*Quito\b.*$|,?\s*Ecuador\b.*$', re.I)


def clean_address(a, name):
    if not a:
        return ''
    a = _JUNK.sub('', tidy(a)).strip(' ,;-')
    a = re.sub(r'\s{2,}', ' ', a)
    if norm(a) == norm(name) or len(a) < 4:
        return ''
    return a if len(a) <= 64 else a[:61].rstrip(' ,') + '…'


def build(parquet):
    import duckdb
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

    def cat_of(basic, top, sub):
        if sub in SUBS and basic in CATS:
            label, group, boost = SUBS[sub], CATS[basic][1], CATS[basic][2]
        elif basic in CATS:
            label, group, boost = CATS[basic]
        else:
            label, group = GROUPS.get(top, ('Lugar', 'servicios'))
            boost = 0
        key = (label, group)
        if key not in cat_index:
            cat_index[key] = len(labels)
            labels.append(label)
            groups.append(group)
        return cat_index[key], boost

    seen = set()
    out = []
    for name, basic, top, conf, sub, lat, lng, addr, brand, _, _ in rows:
        if basic in SKIP:
            continue
        name = clean_name(name)
        if len(name) < 2 or len(name) > 70:
            continue
        key = same_place(name, lat, lng)
        if key in seen:
            continue
        seen.add(key)
        ci, boost = cat_of(basic, top, sub)
        prior = round(conf * 60) + boost + (8 if brand else 0)
        out.append([name, ci, round(lat * 1e5), round(lng * 1e5),
                    clean_address(addr, name), min(prior, 100)])

    on_point = Counter((r[2], r[3]) for r in out)
    out = [r for r in out if on_point[r[2], r[3]] < MAX_ON_A_POINT]

    data = {
        'version': parquet_release(parquet),
        'attribution': 'Overture Maps Foundation (CDLA Permissive 2.0 / Apache 2.0); '
                       'incluye datos de Meta, Microsoft y Foursquare',
        'columns': ['name', 'category', 'lat_e5', 'lng_e5', 'address', 'prior'],
        'categories': labels,
        'groups': groups,
        'places': out,
    }
    write(data)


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
        build(sys.argv[2])
    elif cmd == 'clean':
        clean()
    else:
        sys.exit(__doc__)
