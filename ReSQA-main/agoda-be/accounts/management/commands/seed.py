"""Seed demo data: `python manage.py seed` (add --flush to wipe seeded tables first).

Images point at files already in media/. All demo accounts use password 123456.
"""
import random
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import CustomUser
from accommodationtype.models import AccommodationType
from activities.models import Activity, ActivityDate, ActivityImage, ActivityPackage
from airlines.models import Aircraft, Airline
from airports.models import Airport
from cars.models import Car
from cities.models import City
from countries.models import Country
from faqs.models import FAQ
from flights.models import Flight, FlightLeg, SeatClassPricing
from handbooks.models import Handbook
from hotels.models import Hotel, HotelImage
from neighborhood.models import Neighborhood
from promotions.models import Promotion, PromotionType, RoomPromotion
from quick_info.models import QuickInfo
from rooms.models import Room, RoomAmenity, RoomImage
from travel_tips.models import TravelTip

PASSWORD = "123456"
M = "/media/"

COUNTRIES = [
    ("Việt Nam", "+84", "viet-nam.jpg"),
    ("Hàn Quốc", "+82", "han-quoc.jpg"),
    ("Nhật Bản", "+81", "nhat-ban.jpg"),
]
# name, country, city image, handbook image, airport (code, name, lat, lng)
CITIES = [
    ("Hà Nội", "Việt Nam", "hanoi.jpg", "ha-noi.jpg", ("HAN", "Sân bay Nội Bài", 21.2187, 105.8042)),
    ("Hồ Chí Minh", "Việt Nam", "ho-chi-minh.jpg", "ho-chi-minh.jpg", ("SGN", "Sân bay Tân Sơn Nhất", 10.8188, 106.6519)),
    ("Đà Nẵng", "Việt Nam", "da-nang.jpg", "da-nang.jpg", ("DAD", "Sân bay Đà Nẵng", 16.0439, 108.1994)),
    ("Đà Lạt", "Việt Nam", "da-lat.jpg", "da-lat.jpg", ("DLI", "Sân bay Liên Khương", 11.75, 108.367)),
    ("Nha Trang", "Việt Nam", "nha-trang.jpg", "nha-trang.jpg", ("CXR", "Sân bay Cam Ranh", 11.998, 109.219)),
    ("Phú Quốc", "Việt Nam", "dao-phu-quoc.jpg", "phu-quoc.jpg", ("PQC", "Sân bay Phú Quốc", 10.1698, 103.9931)),
    ("Hội An", "Việt Nam", "hoi-an.jpg", "hoi-an.webp", None),
    ("Huế", "Việt Nam", "hue.jpg", "hue.jpg", ("HUI", "Sân bay Phú Bài", 16.4015, 107.7026)),
    ("Hạ Long", "Việt Nam", "ha-long.jpg", "ha-long.jpg", None),
    ("Seoul", "Hàn Quốc", "seoul.jpg", "seoul.jpg", ("ICN", "Sân bay Incheon", 37.4602, 126.4407)),
]
CITY_COORDS = {
    "Hà Nội": (21.0285, 105.8542), "Hồ Chí Minh": (10.7769, 106.7009),
    "Đà Nẵng": (16.0544, 108.2022), "Đà Lạt": (11.9404, 108.4583),
    "Nha Trang": (12.2388, 109.1967), "Phú Quốc": (10.2899, 103.984),
    "Hội An": (15.8801, 108.338), "Huế": (16.4637, 107.5909),
    "Hạ Long": (20.9101, 107.1839), "Seoul": (37.5665, 126.978),
}
AIRLINES = [
    ("Vietnam Airlines", "VN", "vietnam-airline.png"),
    ("Vietjet Air", "VJ", "vietjet-air.png"),
    ("Bamboo Airways", "QH", "bamboo-airways.png"),
    ("Vietravel Airlines", "VU", "vietravel-airline.png"),
]
CARS = [
    ("Sedan 4 chỗ", 4, 2, 12000, "sedan.jpg"),
    ("Xe điện 4 chỗ", 4, 2, 11000, "electric-car.jpg"),
    ("Minivan 7 chỗ", 7, 4, 15000, "minivan.jpg"),
    ("Van 16 chỗ", 16, 10, 20000, "van.jpg"),
    ("Coach 29 chỗ", 29, 20, 28000, "coach.jpg"),
]
HOTEL_NAMES = ["Grand Palace Hotel", "Sunrise Boutique", "Riverside Resort", "City Center Inn"]
ROOM_TYPES = [
    ("Phòng Tiêu chuẩn", 800000, 2, 0, 1, 22),
    ("Phòng Deluxe", 1400000, 2, 1, 1, 30),
    ("Phòng Gia đình", 2200000, 4, 2, 2, 45),
]
AMENITIES = ["Wi-Fi miễn phí", "Điều hòa", "TV màn hình phẳng", "Minibar", "Bữa sáng"]
ACTIVITIES = [
    ("Tour ẩm thực đường phố", "food", 4),
    ("Tour tham quan thành phố 1 ngày", "journey", 8),
    ("Vé tham quan điểm du lịch nổi tiếng", "tourist_attractions", 3),
    ("Lớp học nấu ăn truyền thống", "experience", 3),
]
HANDBOOK_CATS = ["cuisine", "scenic_spots", "best_hotel", "night_life", "travel_information"]


class Command(BaseCommand):
    help = "Seed demo data for local development"

    def add_arguments(self, parser):
        parser.add_argument("--flush", action="store_true", help="Delete seeded data first")

    @transaction.atomic
    def handle(self, *args, flush=False, **kw):
        if flush:
            for model in (Promotion, Flight, Airport, Aircraft, Airline, Car, Country):
                model.objects.all().delete()  # cascades to cities/hotels/rooms/...
            CustomUser.objects.filter(username__in=[u[0] for u in self.users()]).delete()
        elif Country.objects.exists():
            self.stdout.write(self.style.WARNING("Data already exists. Use --flush to reseed."))
            return

        random.seed(42)
        rnd = random.Random(42)
        media = self.media_lists()
        now = timezone.now()

        users = {}
        for username, role, first, last in self.users():
            u = CustomUser(username=username, email=f"{username}@agoda.local", role=role,
                           first_name=first, last_name=last, gender="male",
                           avatar=f"{M}user_images/default-avatar.png",
                           is_staff=role == "admin", is_superuser=role == "admin")
            u.set_password(PASSWORD)
            u.save()
            users[username] = u

        countries = {}
        for name, code, img in COUNTRIES:
            countries[name] = Country.objects.create(
                name=name, calling_code=code, description=f"Khám phá {name}",
                image_handbook=f"{M}country_handbook_images/{img}")

        cities, airports = [], []
        for name, country, img, hb_img, ap in CITIES:
            city = City.objects.create(
                name=name, country=countries[country], image=f"{M}city_images/{img}",
                image_handbook=f"{M}city_handbook_images/{hb_img}",
                description=f"{name} là điểm đến hấp dẫn với nhiều cảnh đẹp và ẩm thực phong phú.")
            cities.append(city)
            if ap:
                code, ap_name, lat, lng = ap
                airports.append(Airport.objects.create(
                    city=city, code=code, name=ap_name, lat=lat, lng=lng,
                    location=f"{name}, {country}"))
            for acc in ("Khách sạn", "Resort", "Homestay"):
                AccommodationType.objects.create(city=city, name=acc)
            for nb in ("Trung tâm", "Ven biển" if name in ("Đà Nẵng", "Nha Trang", "Phú Quốc") else "Phố cổ"):
                Neighborhood.objects.create(city=city, name=f"{nb} {name}")
            FAQ.objects.create(city=city, question=f"Thời điểm nào nên du lịch {name}?",
                               answer="Mùa khô (tháng 1 - tháng 4) thời tiết dễ chịu nhất.")
            QuickInfo.objects.create(city=city, label="Ngôn ngữ", value="Tiếng Việt" if country == "Việt Nam" else "Tiếng Hàn")
            QuickInfo.objects.create(city=city, label="Giá phòng trung bình", value="1.200.000 VND", highlight=True)
            TravelTip.objects.create(city=city, title=f"Di chuyển ở {name}", type="transport",
                                     content="Taxi công nghệ và xe máy là lựa chọn phổ biến.")

        # Hotels + rooms
        hotel_imgs, room_imgs = media["hotel_images"], media["room_images"]
        rp_promo = Promotion.objects.create(
            title="Giảm 10% đặt phòng", description="Áp dụng cho mọi khách sạn",
            discount_percent=10, start_date=now - timedelta(days=1), end_date=now + timedelta(days=90),
            promotion_type=PromotionType.HOTEL, image=f"{M}promotions_images/10saleoff.png")
        all_rooms = []
        for city in cities:
            lat0, lng0 = CITY_COORDS[city.name]
            for i, hname in enumerate(HOTEL_NAMES[:3]):
                hotel = Hotel.objects.create(
                    city=city, owner=users["owner"], name=f"{hname} {city.name}",
                    description=f"Khách sạn {hname} nằm ở trung tâm {city.name}, tiện nghi hiện đại.",
                    lat=lat0 + rnd.uniform(-0.02, 0.02), lng=lng0 + rnd.uniform(-0.02, 0.02),
                    location=f"{rnd.randint(1, 200)} Đường Chính, {city.name}",
                    mostFeature="Hồ bơi, Spa, Nhà hàng", facilities="Wi-Fi, Bãi đỗ xe, Lễ tân 24h",
                    regulation="Nhận phòng 14:00, trả phòng 12:00",
                    avg_star=round(rnd.uniform(3.5, 5.0), 1), review_count=rnd.randint(5, 300),
                    total_click=rnd.randint(0, 500))
                for img in rnd.sample(hotel_imgs, 4):
                    HotelImage.objects.create(hotel=hotel, image=f"{M}hotel_images/{img}")
                for rtype, price, adults, children, beds, area in ROOM_TYPES:
                    room = Room.objects.create(
                        hotel=hotel, room_type=rtype, price_per_night=price * (1 + i * 0.3),
                        adults_capacity=adults, children_capacity=children, beds=beds, area_m2=area,
                        total_rooms=10, available_rooms=10, start_date=now.date(),
                        end_date=(now + timedelta(days=365)).date(),
                        description=f"{rtype} rộng {area}m², view đẹp.")
                    all_rooms.append(room)
                    for img in rnd.sample(room_imgs, 2):
                        RoomImage.objects.create(room=room, image=f"{M}room_images/{img}")
                    for a in rnd.sample(AMENITIES, 3):
                        RoomAmenity.objects.create(room=room, name=a)
        users["staff"].hotel = Hotel.objects.first()
        users["staff"].manager = users["owner"]
        users["staff"].save()
        for room in all_rooms[::4]:
            RoomPromotion.objects.create(promotion=rp_promo, room=room, discount_percent=10)

        # Activities
        act_imgs = media["activity_images"]
        for city in cities:
            for name, cat, hours in ACTIVITIES:
                price = rnd.choice([250000, 450000, 650000, 900000])
                act = Activity.objects.create(
                    event_organizer=users["organizer"], name=f"{name} {city.name}", city=city,
                    category=cat, total_time=hours, avg_price=price,
                    avg_star=round(rnd.uniform(4.0, 5.0), 1), review_count=rnd.randint(0, 200),
                    short_description=f"Trải nghiệm {name.lower()} tại {city.name}.",
                    cancellation_policy="Hủy miễn phí trước 24 giờ.",
                    departure_information="Đón tại khách sạn trong khu trung tâm.")
                for img in rnd.sample(act_imgs, 3):
                    ActivityImage.objects.create(activity=act, image=f"{M}activity_images/{img}")
                for pkg_name, mult in (("Gói tiêu chuẩn", 1), ("Gói VIP", 1.6)):
                    pkg = ActivityPackage.objects.create(activity=act, name=pkg_name)
                    for d in (3, 7, 14, 30):
                        ActivityDate.objects.create(
                            activity_package=pkg, price_adult=price * mult, price_child=price * mult * 0.6,
                            date_launch=now + timedelta(days=d))

        # Handbooks
        hb_imgs = media["handbook_images"]
        for city in cities:
            for cat in HANDBOOK_CATS:
                Handbook.objects.create(
                    author=users["marketing"], title=f"Cẩm nang {cat.replace('_', ' ')} tại {city.name}",
                    city=city, category=cat, image=f"{M}handbook_images/{rnd.choice(hb_imgs)}",
                    short_description=f"Những gợi ý hữu ích khi du lịch {city.name}.",
                    description=f"<p>Bài viết tổng hợp kinh nghiệm du lịch {city.name}.</p>",
                    avg_star=round(rnd.uniform(4.0, 5.0), 1))

        # Airlines, aircraft, flights
        airlines = []
        for name, code, logo in AIRLINES:
            al = Airline.objects.create(name=name, code=code, logo=f"{M}airline_logo_images/{logo}",
                                        flight_operations_staff=users["flightops"],
                                        description=f"Hãng hàng không {name}")
            ac = Aircraft.objects.create(airline=al, model="Airbus A321", registration_number=f"VN-{code}321",
                                         total_seats=200, economy_seats=170, business_seats=30,
                                         manufacture_year=2018)
            airlines.append((al, ac))
        vn_airports = [a for a in airports if a.code != "ICN"]
        n = 0
        for dep in vn_airports:
            for arr in vn_airports:
                if dep == arr:
                    continue
                for day in (1, 2, 3, 5, 7):
                    al, ac = airlines[n % len(airlines)]
                    n += 1
                    dur = rnd.choice([60, 75, 90, 120])
                    start = (now + timedelta(days=day)).replace(hour=rnd.choice([6, 9, 13, 17, 20]), minute=0, second=0, microsecond=0)
                    fl = Flight.objects.create(airline=al, aircraft=ac, total_duration=dur,
                                               baggage_included=True, base_price=rnd.choice([900000, 1200000, 1600000]))
                    FlightLeg.objects.create(flight=fl, departure_time=start, arrival_time=start + timedelta(minutes=dur),
                                             departure_airport=dep, arrival_airport=arr,
                                             flight_code=f"{al.code} {100 + n}", duration_minutes=dur)
                    SeatClassPricing.objects.create(flight=fl, seat_class="economy", multiplier=1, capacity=170, available_seats=170)
                    SeatClassPricing.objects.create(flight=fl, seat_class="business", multiplier=2.5, capacity=30,
                                                    available_seats=30, has_meal=True, has_lounge_access=True,
                                                    has_priority_boarding=True)

        # Cars
        for name, cap, lug, price, img in CARS:
            Car.objects.create(user=users["driver"], name=name, capacity=cap, luggage=lug,
                               price_per_km=price, avg_speed=40, avg_star=4.5,
                               image=f"{M}car_images/{img}", description=f"{name} đời mới, sạch sẽ.")

        for title, ptype, img in (("Ưu đãi vé máy bay", PromotionType.FLIGHT, "all-flight.png"),
                                  ("Ưu đãi hoạt động mùa đông", PromotionType.ACTIVITY, "chum-tour-mua-dong.webp"),
                                  ("Giảm giá thuê xe", PromotionType.CAR, "kmco.png")):
            Promotion.objects.create(title=title, discount_percent=15, promotion_type=ptype,
                                     start_date=now - timedelta(days=1), end_date=now + timedelta(days=60),
                                     image=f"{M}promotions_images/{img}")

        self.stdout.write(self.style.SUCCESS(
            f"Seeded: {Country.objects.count()} countries, {City.objects.count()} cities, "
            f"{Hotel.objects.count()} hotels, {Room.objects.count()} rooms, "
            f"{Activity.objects.count()} activities, {Flight.objects.count()} flights, "
            f"{Handbook.objects.count()} handbooks, {Car.objects.count()} cars. "
            f"Accounts (password {PASSWORD}): " + ", ".join(users)))

    @staticmethod
    def users():
        return [
            ("admin", "admin", "Admin", "System"),
            ("owner", "owner", "Chủ", "Khách sạn"),
            ("staff", "hotel_staff", "Nhân viên", "Khách sạn"),
            ("organizer", "event_organizer", "Nhà tổ chức", "Sự kiện"),
            ("marketing", "marketing_manager", "Quản lý", "Marketing"),
            ("flightops", "flight_operations_staff", "Điều hành", "Bay"),
            ("driver", "driver", "Tài xế", "Một"),
            ("customer", "customer", "Nguyễn", "Văn A"),
        ]

    @staticmethod
    def media_lists():
        from pathlib import Path
        from django.conf import settings
        root = Path(settings.MEDIA_ROOT)
        return {d: sorted(p.name for p in (root / d).iterdir() if p.is_file())
                for d in ("hotel_images", "room_images", "activity_images", "handbook_images")}
