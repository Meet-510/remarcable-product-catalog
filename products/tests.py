from django.test import TestCase
from django.urls import reverse

from .models import Category, Product, Tag


class ProductListTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.electronics = Category.objects.create(name="Electronics")
        cls.clothing = Category.objects.create(name="Clothing")
        cls.wireless = Tag.objects.create(name="wireless")
        cls.portable = Tag.objects.create(name="portable")
        cls.rechargeable = Tag.objects.create(name="rechargeable")

        headphones = Product.objects.create(
            name="Wireless Headphones",
            description="Lightweight wireless headphones with rechargeable battery.",
            category=cls.electronics,
        )
        headphones.tags.set([cls.wireless, cls.rechargeable])
        speaker = Product.objects.create(
            name="Bluetooth Speaker",
            description="Portable wireless speaker with rechargeable battery.",
            category=cls.electronics,
        )
        speaker.tags.set([cls.wireless, cls.portable, cls.rechargeable])
        power_bank = Product.objects.create(
            name="Power Bank",
            description="Portable rechargeable power bank for mobile devices.",
            category=cls.electronics,
        )
        power_bank.tags.set([cls.portable, cls.rechargeable])
        poncho = Product.objects.create(
            name="Portable Rain Poncho",
            description="Waterproof poncho that folds into a small pouch.",
            category=cls.clothing,
        )
        poncho.tags.set([cls.portable])
        Product.objects.create(
            name="Cotton T-Shirt",
            description="Lightweight cotton T-shirt for everyday wear.",
            category=cls.clothing,
        )

    def get_product_names(self, params):
        response = self.client.get(reverse("product_list"), params)
        self.assertEqual(response.status_code, 200)
        return [product.name for product in response.context["products"]]

    def test_no_filters_returns_all_products(self):
        response = self.client.get(reverse("product_list"))

        self.assertEqual(
            [product.name for product in response.context["products"]],
            [
                "Bluetooth Speaker",
                "Cotton T-Shirt",
                "Portable Rain Poncho",
                "Power Bank",
                "Wireless Headphones",
            ],
        )
        self.assertContains(response, "Tags: No tags")

    def test_listing_does_not_query_per_product(self):
        # Products, prefetched product tags, category options and tag options.
        with self.assertNumQueries(4):
            self.client.get(reverse("product_list"))

    def test_description_search_is_case_insensitive(self):
        expected = ["Bluetooth Speaker", "Wireless Headphones"]

        self.assertEqual(self.get_product_names({"q": "wireless"}), expected)
        self.assertEqual(self.get_product_names({"q": "WIRELESS"}), expected)

    def test_description_search_ignores_name_category_and_tags(self):
        # The poncho has "portable" in its name and tags, not its description.
        self.assertEqual(
            self.get_product_names({"q": "portable"}),
            ["Bluetooth Speaker", "Power Bank"],
        )
        self.assertEqual(self.get_product_names({"q": "Electronics"}), [])

    def test_blank_search_is_ignored(self):
        self.assertEqual(len(self.get_product_names({"q": ""})), 5)
        self.assertEqual(len(self.get_product_names({"q": "   "})), 5)

    def test_category_filter(self):
        self.assertEqual(
            self.get_product_names({"category": self.clothing.pk}),
            ["Cotton T-Shirt", "Portable Rain Poncho"],
        )

    def test_single_tag_filter(self):
        self.assertEqual(
            self.get_product_names({"tags": [self.wireless.pk]}),
            ["Bluetooth Speaker", "Wireless Headphones"],
        )

    def test_multiple_tags_match_any_tag_and_return_each_product_once(self):
        self.assertEqual(
            self.get_product_names({"tags": [self.wireless.pk, self.portable.pk]}),
            [
                "Bluetooth Speaker",
                "Portable Rain Poncho",
                "Power Bank",
                "Wireless Headphones",
            ],
        )

    def test_combined_filters_must_all_match(self):
        params = {
            "q": "portable",
            "category": self.electronics.pk,
            "tags": [self.wireless.pk, self.rechargeable.pk],
        }
        self.assertEqual(
            self.get_product_names(params), ["Bluetooth Speaker", "Power Bank"]
        )

        params["tags"] = [self.wireless.pk]
        self.assertEqual(self.get_product_names(params), ["Bluetooth Speaker"])

        params["category"] = self.clothing.pk
        self.assertEqual(self.get_product_names(params), [])

    def test_no_matches_shows_empty_message(self):
        response = self.client.get(reverse("product_list"), {"q": "submarine"})

        self.assertContains(response, "No products found.")

    def test_malformed_ids_are_ignored(self):
        params = {"category": "abc", "tags": ["x", "-1", "0", "1.5"]}
        self.assertEqual(len(self.get_product_names(params)), 5)

        params = {"category": "99999999999999999999", "tags": ["x", self.wireless.pk]}
        self.assertEqual(
            self.get_product_names(params),
            ["Bluetooth Speaker", "Wireless Headphones"],
        )

    def test_unknown_ids_return_no_products(self):
        self.assertEqual(self.get_product_names({"category": 999}), [])
        self.assertEqual(self.get_product_names({"tags": [999]}), [])

    def test_selected_filters_are_kept_in_form(self):
        response = self.client.get(
            reverse("product_list"),
            {
                "q": " portable ",
                "category": self.electronics.pk,
                "tags": [self.wireless.pk, self.rechargeable.pk],
            },
        )

        self.assertContains(
            response,
            '<input type="search" id="q" name="q" value="portable">',
            html=True,
        )
        self.assertContains(
            response,
            f'<option value="{self.electronics.pk}" selected>Electronics</option>',
            html=True,
        )
        for tag in [self.wireless, self.rechargeable]:
            self.assertContains(
                response,
                f'<input type="checkbox" name="tags" value="{tag.pk}" checked>',
                html=True,
            )
        self.assertContains(
            response,
            f'<input type="checkbox" name="tags" value="{self.portable.pk}">',
            html=True,
        )
