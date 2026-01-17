class Property:
    """Unified Property Data Model (AI & Dataset Aligned)"""

    def __init__(
        self,
        title,
        location,
        prop_type,
        area,
        bedrooms,
        bathrooms,
        price=None,
        description="",

        # -------- Apartment --------
        apartment_floors=None,
        apartment_elevators=None,
        apartment_unit_type=None,
        apartment_covered_parking=None,
        apartment_view=None,
        apartment_services_distance=None,
        apartment_fire_alarm=None,
        apartment_cctv=None,
        apartment_security=None,

        # -------- Villa --------
        villa_floors=None,
        villa_view=None,
        villa_services_distance=None,
        villa_private_garden=None,
        villa_private_swimming_pool=None,
        villa_outdoor_majlis=None,
        villa_covered_parking=None,
        villa_storage_room=None,
        villa_cctv_alarm_system=None,

        # -------- Townhouse --------
        townhouse_floors=None,
        townhouse_view=None,
        townhouse_services_distance=None,
        townhouse_backyard=None,
        townhouse_covered_parking=None,
        townhouse_storage_room=None,
        townhouse_cctv_alarm_system=None,

        # -------- Commercial --------
        commercial_floor_number=None,
        commercial_building_view=None,
        commercial_elevators=None,
        commercial_reception_area=None,
        commercial_internet_speed=None,
        commercial_staff_parking=None,
        commercial_visitor_parking=None,
        commercial_fire_alarm=None,
        commercial_security=None,
    ):
        # Core
        self.title = title
        self.location = location
        self.type = prop_type
        self.area = area
        self.bedrooms = bedrooms
        self.bathrooms = bathrooms
        self.price = price
        self.description = description

        # Apartment
        self.apartment_floors = apartment_floors
        self.apartment_elevators = apartment_elevators
        self.apartment_unit_type = apartment_unit_type
        self.apartment_covered_parking = apartment_covered_parking
        self.apartment_view = apartment_view
        self.apartment_services_distance = apartment_services_distance
        self.apartment_fire_alarm = apartment_fire_alarm
        self.apartment_cctv = apartment_cctv
        self.apartment_security = apartment_security

        # Villa
        self.villa_floors = villa_floors
        self.villa_view = villa_view
        self.villa_services_distance = villa_services_distance
        self.villa_private_garden = villa_private_garden
        self.villa_private_swimming_pool = villa_private_swimming_pool
        self.villa_outdoor_majlis = villa_outdoor_majlis
        self.villa_covered_parking = villa_covered_parking
        self.villa_storage_room = villa_storage_room
        self.villa_cctv_alarm_system = villa_cctv_alarm_system

        # Townhouse
        self.townhouse_floors = townhouse_floors
        self.townhouse_view = townhouse_view
        self.townhouse_services_distance = townhouse_services_distance
        self.townhouse_backyard = townhouse_backyard
        self.townhouse_covered_parking = townhouse_covered_parking
        self.townhouse_storage_room = townhouse_storage_room
        self.townhouse_cctv_alarm_system = townhouse_cctv_alarm_system

        # Commercial
        self.commercial_floor_number = commercial_floor_number
        self.commercial_building_view = commercial_building_view
        self.commercial_elevators = commercial_elevators
        self.commercial_reception_area = commercial_reception_area
        self.commercial_internet_speed = commercial_internet_speed
        self.commercial_staff_parking = commercial_staff_parking
        self.commercial_visitor_parking = commercial_visitor_parking
        self.commercial_fire_alarm = commercial_fire_alarm
        self.commercial_security = commercial_security

    def to_dict(self):
        """Convert property to unified dataset dictionary"""
        return self.__dict__

    def __repr__(self):
        return f"Property({self.title}, {self.location}, {self.type}, {self.price} OMR)"
