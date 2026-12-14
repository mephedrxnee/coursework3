from api_client import NominatimAPI, OpenSkyAPI
from db_manager import DBManager


def main():
    # 10 стран для выполнения критерия
    countries = [
        "USA", "UK", "Germany", "France", "Spain",
        "Italy", "Canada", "China", "Japan", "Brazil"
    ]

    nominatim = NominatimAPI()
    opensky = OpenSkyAPI()
    db = DBManager()

    print("Создание таблиц в базе данных...")
    db.create_tables()

    print("\nНачинаем загрузку данных из API...")
    for country in countries:
        print(f"Обработка страны: {country}...")
        bbox = nominatim.get_coordinates(country)

        if bbox:
            planes = opensky.get_airplanes(bbox)
            db.insert_data(country, planes)
            print(f"  -> Найдено и сохранено самолетов: {len(planes)}")
        else:
            print(f"  -> Не удалось получить координаты для {country}")
            db.insert_data(country, [])

    print("\n--- РЕЗУЛЬТАТЫ ИЗ БАЗЫ ДАННЫХ ---")

    print("\n1. Страны и количество самолетов (JOIN):")
    for row in db.get_countries_and_aeroplanes_count():
        print(f"   {row[0]}: {row[1]} шт.")

    print(f"\n2. Средняя скорость всех самолетов: {db.get_avg_speed()} м/с")

    print("\n3. Самолеты со скоростью выше средней (Топ-5):")
    higher_speed = db.get_aeroplanes_with_higher_speed()
    for row in higher_speed[:5]:
        print(f"   {row[0]}: {row[1]} м/с")

    print("\n4. Поиск по ключевому слову 'ACA' (Air Canada):")
    keyword_planes = db.get_aeroplanes_with_keyword("ACA")
    if keyword_planes:
        for row in keyword_planes:
            print(f"   {row[0]}: {row[1]} м/с")
    else:
        print("   Самолеты с таким позывным не найдены.")

    db.close()
    print("\nРабота программы завершена.")


if __name__ == "__main__":
    main()