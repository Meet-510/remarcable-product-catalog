from django.shortcuts import render

from .models import Category, Product, Tag

# Larger values overflow SQLite's 64-bit integers and cannot be a real ID.
MAX_ID = 2**63 - 1


def parse_id(value: str) -> int | None:
    """Return a positive integer ID, or None if the value is not one."""
    try:
        number = int(value)
    except ValueError:
        return None
    return number if 0 < number <= MAX_ID else None


def product_list(request):
    search = request.GET.get("q", "").strip()
    category_id = parse_id(request.GET.get("category", ""))
    tag_ids = []
    for value in request.GET.getlist("tags"):
        tag_id = parse_id(value)
        if tag_id:
            tag_ids.append(tag_id)

    products = (
        Product.objects.select_related("category")
        .prefetch_related("tags")
        .order_by("name", "pk")
    )
    if search:
        products = products.filter(description__icontains=search)
    if category_id:
        products = products.filter(category_id=category_id)
    if tag_ids:
        # Joining through tags returns a product once per matching tag.
        products = products.filter(tags__id__in=tag_ids).distinct()

    return render(
        request,
        "products/product_list.html",
        {
            "products": products,
            "categories": Category.objects.order_by("name"),
            "tags": Tag.objects.order_by("name"),
            "search": search,
            "selected_category": category_id,
            "selected_tags": tag_ids,
        },
    )
