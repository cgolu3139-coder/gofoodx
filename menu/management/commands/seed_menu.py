from django.core.management.base import BaseCommand
from menu.models import Category, MenuItem


CATEGORIES = [
    {"name": "Appetizers", "display_order": 1},
    {"name": "Main Course", "display_order": 2},
    {"name": "Desserts", "display_order": 3},
    {"name": "Beverages", "display_order": 4},
]

ITEMS = [
    # (category name, item name, description, price, is_vegetarian, prep_time)
    ("Appetizers", "Paneer Tikka", "Chargrilled cottage cheese cubes marinated in spiced yogurt.", 220, True, 15),
    ("Appetizers", "Chicken 65", "Crispy, spicy deep-fried chicken bites, South Indian style.", 260, False, 20),
    ("Appetizers", "Veg Spring Rolls", "Crunchy rolls stuffed with mixed vegetables, served with chili sauce.", 180, True, 12),

    ("Main Course", "Butter Chicken", "Tandoori chicken simmered in a rich, creamy tomato gravy.", 340, False, 25),
    ("Main Course", "Paneer Butter Masala", "Soft paneer cubes in a velvety butter-tomato sauce.", 300, True, 20),
    ("Main Course", "Chicken Biryani", "Fragrant basmati rice layered with spiced chicken and saffron.", 320, False, 30),
    ("Main Course", "Veg Biryani", "Basmati rice cooked with mixed vegetables and whole spices.", 260, True, 25),
    ("Main Course", "Dal Makhani", "Slow-cooked black lentils finished with cream and butter.", 240, True, 30),

    ("Desserts", "Gulab Jamun", "Soft milk dumplings soaked in rose-scented sugar syrup.", 120, True, 5),
    ("Desserts", "Chocolate Brownie", "Warm fudgy brownie served with a scoop of vanilla ice cream.", 180, True, 10),

    ("Beverages", "Masala Chai", "Spiced Indian tea brewed with milk and aromatic spices.", 60, True, 5),
    ("Beverages", "Cold Coffee", "Chilled blended coffee topped with a scoop of ice cream.", 140, True, 5),
    ("Beverages", "Fresh Lime Soda", "Refreshing lime juice with soda, sweet or salted.", 90, True, 3),
]


class Command(BaseCommand):
    help = "Seed the database with sample categories and menu items so the storefront isn't empty."

    def handle(self, *args, **options):
        cat_lookup = {}
        for cat in CATEGORIES:
            obj, created = Category.objects.get_or_create(
                name=cat["name"],
                defaults={"display_order": cat["display_order"]},
            )
            cat_lookup[cat["name"]] = obj
            self.stdout.write(self.style.SUCCESS(f"{'Created' if created else 'Exists'}: category '{obj.name}'"))

        for cat_name, name, description, price, is_veg, prep_time in ITEMS:
            obj, created = MenuItem.objects.get_or_create(
                name=name,
                category=cat_lookup[cat_name],
                defaults={
                    "description": description,
                    "price": price,
                    "is_vegetarian": is_veg,
                    "is_available": True,
                    "preparation_time": prep_time,
                },
            )
            self.stdout.write(self.style.SUCCESS(f"{'Created' if created else 'Exists'}: item '{obj.name}'"))

        self.stdout.write(self.style.SUCCESS("Done! Refresh your menu page to see the items."))
