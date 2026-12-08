from django.core.management.base import BaseCommand
from menu.models import Category, MenuItem, Table


MENU_DATA = [
    {
        "name_en": "Mo:Mo", "name_np": "म:म", "sort_order": 1,
        "items": [
            {"name_en": "Chicken Steam",  "name_np": "चिकन स्टिम",  "price": 120, "image": "chicken_steam_momo.jpg"},
            {"name_en": "Chicken Jhol",   "name_np": "चिकन झोल",    "price": 140, "image": "chicken_jhol_momo.jpg"},
            {"name_en": "Chicken Fried",  "name_np": "चिकन फ्राइड", "price": 140, "image": "chicken_fried_momo.jpg"},
            {"name_en": "Chicken Chilly", "name_np": "चिकन चिल्ली", "price": 150, "image": "chicken_chilly_momo.jpg"},
            {"name_en": "Veg Steam",      "name_np": "भेज स्टिम",   "price": 95,  "image": "veg_steam_momo.jpg"},
            {"name_en": "Veg Jhol",       "name_np": "भेज झोल",     "price": 110, "image": "veg_jhol_momo.jpg"},
            {"name_en": "Veg Fried",      "name_np": "भेज फ्राइड",  "price": 110, "image": "veg_fried_momo.jpg"},
            {"name_en": "Veg Chilly",     "name_np": "भेज चिल्ली",  "price": 110, "image": "veg_chilly_momo.jpg"},
        ],
    },
    {
        "name_en": "Chowmein", "name_np": "चाउमिन", "sort_order": 2,
        "items": [
            {"name_en": "Chicken Chowmein",      "name_np": "चिकन चाउमिन",        "price": 120, "image": "chicken_chowmein.jpg"},
            {"name_en": "Veg Chowmein",          "name_np": "भेज चाउमिन",         "price": 100, "image": "veg_chowmein.jpg"},
            {"name_en": "Chicken Thukpa",        "name_np": "चिकन थुक्पा",        "price": 120, "image": "chicken_thukpa.jpg"},
            {"name_en": "Veg Thukpa",            "name_np": "भेज थुक्पा",         "price": 100, "image": "veg_thukpa.jpg"},
            {"name_en": "Chicken Keema Noodles", "name_np": "चिकन कीमा नुडल्स",  "price": 140, "image": "chicken_keema_noodles.jpg"},
        ],
    },
    {
        "name_en": "Fried Rice", "name_np": "भात फ्राइड", "sort_order": 3,
        "items": [
            {"name_en": "Chicken/Sausage Fried Rice", "name_np": "चिकन/सॉसेज फ्राइड राइस", "price": 120, "image": "chicken_sausage_fried_rice.jpg"},
            {"name_en": "Egg Fried Rice",             "name_np": "अण्डा फ्राइड राइस",       "price": 110, "image": "egg_fried_rice.jpg"},
            {"name_en": "Veg Fried Rice",             "name_np": "भेज फ्राइड राइस",         "price": 100, "image": "veg_fried_rice.jpg"},
        ],
    },
    {
        "name_en": "Biryani", "name_np": "बिरयानी", "sort_order": 4,
        "items": [
            {"name_en": "Chicken Biryani", "name_np": "चिकन बिरयानी", "price": 160, "image": "chicken_biryani.jpg"},
            {"name_en": "Veg Biryani",     "name_np": "भेज बिरयानी",  "price": 120, "image": "veg_biryani.jpg"},
        ],
    },
    {
        "name_en": "Burger", "name_np": "बर्गर", "sort_order": 5,
        "items": [
            {"name_en": "Chicken Burger", "name_np": "चिकन बर्गर", "price": 120, "image": "chicken_burger.jpg"},
            {"name_en": "Veg Burger",     "name_np": "भेज बर्गर",  "price": 100, "image": "veg_burger.jpg"},
        ],
    },
    {
        "name_en": "Sandwich", "name_np": "स्यान्डविच", "sort_order": 6,
        "items": [
            {"name_en": "Veg Sandwich",    "name_np": "भेज स्यान्डविच", "price": 100, "image": "veg_sandwich.jpg"},
            {"name_en": "Cheese Sandwich", "name_np": "चिज स्यान्डविच", "price": 120, "image": "cheese_sandwich.jpg"},
        ],
    },
    {
        "name_en": "Pasta", "name_np": "पास्ता", "sort_order": 7,
        "items": [
            {"name_en": "Chicken/Sausage Pasta", "name_np": "चिकन/सॉसेज पास्ता", "price": 130, "image": "chicken_sausage_pasta.jpg"},
            {"name_en": "Egg Pasta",             "name_np": "अण्डा पास्ता",       "price": 120, "image": "egg_pasta.jpg"},
            {"name_en": "Veg Pasta",             "name_np": "भेज पास्ता",         "price": 100, "image": "veg_pasta.jpg"},
        ],
    },
    {
        "name_en": "Veg Items", "name_np": "भेज परिकार", "sort_order": 8,
        "items": [
            {"name_en": "Puri Tarkari",    "name_np": "पुरी तरकारी",        "price": 90,  "image": "puri_tarkari.jpg"},
            {"name_en": "Paratha Tarkari", "name_np": "पराठा तरकारी",       "price": 80,  "image": "paratha_tarkari.jpg"},
            {"name_en": "Samosa Curry",    "name_np": "समोसा करी",          "price": 80,  "image": "samosa_curry.jpg"},
            {"name_en": "Pakoda",          "name_np": "पकोडा",              "price": 80,  "image": "pakoda.jpg"},
            {"name_en": "Samosa Chat",     "name_np": "समोसा च्याट",        "price": 100, "image": "samosa_chat.jpg"},
            {"name_en": "Waiwai Sadheko",  "name_np": "वाईवाई साधेको",      "price": 60,  "image": "waiwai_sadheko.jpg"},
            {"name_en": "Chana",           "name_np": "चना",                "price": 30,  "image": "chana.jpg"},
            {"name_en": "Aaloo Zeera",     "name_np": "आलु जिरा",           "price": 30,  "image": "aaloo_zeera.jpg"},
        ],
    },
    {
        "name_en": "Egg", "name_np": "अण्डा", "sort_order": 9,
        "items": [
            {"name_en": "Egg", "name_np": "अण्डा", "price": 30, "image": "egg.jpg"},
        ],
    },
    {
        "name_en": "Lunch Set", "name_np": "लन्च सेट", "sort_order": 10,
        "items": [
            {"name_en": "Veg Khana",                 "name_np": "भेज खाना",           "price": 115, "image": "veg_khana.jpg"},
            {"name_en": "Fish/Chicken/Paneer Khana", "name_np": "माछा/चिकन/पनिर खाना", "price": 165, "image": "fish_chicken_paneer_khana.jpg"},
            {"name_en": "Mutton Khana",              "name_np": "खसी खाना",           "price": 350, "image": "mutton_khana.jpg"},
        ],
    },
    {
        "name_en": "Hot Drinks", "name_np": "तातो पेय", "sort_order": 11,
        "items": [
            {"name_en": "Black Tea",    "name_np": "कालो चिया",  "price": 15, "image": "black_tea.jpg"},
            {"name_en": "Milk Tea",     "name_np": "दूध चिया",   "price": 25, "image": "milk_tea.jpg"},
            {"name_en": "Black Coffee", "name_np": "कालो कफी",   "price": 40, "image": "black_coffee.jpg"},
            {"name_en": "Milk Coffee",  "name_np": "दूध कफी",    "price": 50, "image": "milk_coffee.jpg"},
            {"name_en": "Lemon Tea",    "name_np": "लेमन चिया",  "price": 25, "image": "lemon_tea.jpg"},
        ],
    },
]

TABLES = list(range(1, 10))


class Command(BaseCommand):
    help = "Seed the database with menu data including images"

    def handle(self, *args, **options):
        self.stdout.write("Seeding menu data...")
        for cat_data in MENU_DATA:
            category, _ = Category.objects.update_or_create(
                name_en=cat_data["name_en"],
                defaults={"name_np": cat_data["name_np"], "sort_order": cat_data["sort_order"]},
            )
            for item_data in cat_data["items"]:
                MenuItem.objects.update_or_create(
                    name_en=item_data["name_en"],
                    category=category,
                    defaults={
                        "name_np": item_data["name_np"],
                        "price": item_data["price"],
                        "is_available": True,
                        "image": item_data["image"],
                    },
                )
        for n in TABLES:
            Table.objects.get_or_create(number=n)
        self.stdout.write(self.style.SUCCESS(
            f"Done! Categories: {Category.objects.count()}, "
            f"Items: {MenuItem.objects.count()}, "
            f"Tables: {Table.objects.count()}"
        ))
