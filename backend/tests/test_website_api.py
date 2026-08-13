from fastapi.testclient import TestClient

from app.main import app

from helpers import verified_signup



def test_website_config_requires_authentication(client: TestClient) -> None:
    response = client.get("/api/v1/website/config")

    assert response.status_code == 401
    assert response.json()["detail"] == "Unauthorized"


def test_website_templates_and_config_flow(client: TestClient) -> None:
    verified_signup(client, password="WebsitePass123", shop_slug="website-alpha", email="owner@website-alpha.com")

    templates_response = client.get("/api/v1/website/templates")
    assert templates_response.status_code == 200
    assert len(templates_response.json()["items"]) >= 3

    config_response = client.get("/api/v1/website/config")
    assert config_response.status_code == 200
    config_payload = config_response.json()
    assert config_payload["subdomain"] == "website-alpha"
    assert config_payload["live_url"] == "http://website-alpha.local"
    assert config_payload["is_published"] is False
    assert len(config_payload["sections"]) >= 1

    update_response = client.put(
        "/api/v1/website/config",
        json={
            "website_title": "Website Alpha Market",
            "hero_title": "Website Alpha Fresh Deals",
            "hero_subtitle": "Affordable essentials delivered with trusted local service.",
            "about_text": "Website Alpha Market brings quality groceries and household essentials for families with transparent pricing and friendly support.",
            "contact_phone": "+92-300-1111111",
            "contact_whatsapp": "+92-300-1111111",
            "sections": [
                {
                    "id": "featured-products",
                    "type": "products",
                    "title": "Best Sellers",
                    "subtitle": "Weekly customer favorites",
                    "content": None,
                    "cta_label": None,
                    "cta_href": None,
                    "product_names": [
                        "Cooking oil",
                        "Basmati rice",
                        "Detergent pack",
                    ],
                },
                {
                    "id": "bulk-order-cta",
                    "type": "cta",
                    "title": "Bulk Order Support",
                    "subtitle": None,
                    "content": "Call now for wholesale rates and same-day confirmation.",
                    "cta_label": "Call Now",
                    "cta_href": "tel:+92-300-1111111",
                    "product_names": [],
                },
                {
                    "id": "storefront-photo",
                    "type": "image",
                    "title": "Inside Our Store",
                    "subtitle": "A quick look at our daily essentials section",
                    "content": "Visit us for freshly stocked shelves every morning.",
                    "image_url": "https://example.com/storefront.jpg",
                    "image_alt": "Store aisle with daily essentials",
                    "product_names": [],
                },
            ],
        },
    )
    assert update_response.status_code == 200
    assert update_response.json()["website_title"] == "Website Alpha Market"
    assert len(update_response.json()["sections"]) == 3
    assert update_response.json()["sections"][0]["type"] == "products"
    assert update_response.json()["sections"][2]["type"] == "image"
    assert (
        update_response.json()["sections"][2]["image_url"]
        == "https://example.com/storefront.jpg"
    )

    select_template_response = client.put(
        "/api/v1/website/template",
        json={"template_key": "warm-local"},
    )
    assert select_template_response.status_code == 200
    assert select_template_response.json()["template_key"] == "warm-local"

    publish_response = client.put(
        "/api/v1/website/publish",
        json={"is_published": True},
    )
    assert publish_response.status_code == 200
    assert publish_response.json()["is_published"] is True

    public_response = client.get("/api/v1/website/public/website-alpha")
    assert public_response.status_code == 200
    assert public_response.json()["subdomain"] == "website-alpha"


def test_website_public_endpoint_requires_published_status(client: TestClient) -> None:
    verified_signup(client, password="WebsitePass123", shop_slug="website-beta", email="owner@website-beta.com")

    not_published_response = client.get("/api/v1/website/public/website-beta")
    assert not_published_response.status_code == 404
    assert not_published_response.json()["detail"] == "Website is not published"

    publish_response = client.put(
        "/api/v1/website/publish",
        json={"is_published": True},
    )
    assert publish_response.status_code == 200

    published_response = client.get("/api/v1/website/public/website-beta")
    assert published_response.status_code == 200
    assert published_response.json()["is_published"] is True


def test_website_rejects_invalid_image_section_payload(client: TestClient) -> None:
    verified_signup(client, password="WebsitePass123", shop_slug="website-image", email="owner@website-image.com")

    invalid_prefix_response = client.put(
        "/api/v1/website/config",
        json={
            "website_title": "Website Image Shop",
            "hero_title": "Website Image Hero",
            "hero_subtitle": "Friendly service with clear visuals and trusted support.",
            "about_text": "Website Image Shop helps families discover essentials with practical offers and consistent support every week.",
            "contact_phone": "+92-300-4444444",
            "contact_whatsapp": "+92-300-4444444",
            "sections": [
                {
                    "id": "invalid-image-url",
                    "type": "image",
                    "title": "Invalid Image",
                    "subtitle": None,
                    "content": None,
                    "image_url": "ftp://example.com/photo.jpg",
                    "image_alt": "Invalid image source",
                    "product_names": [],
                }
            ],
        },
    )
    assert invalid_prefix_response.status_code == 422
    assert "image_url" in str(invalid_prefix_response.json()["detail"])

    missing_image_url_response = client.put(
        "/api/v1/website/config",
        json={
            "website_title": "Website Image Shop",
            "hero_title": "Website Image Hero",
            "hero_subtitle": "Friendly service with clear visuals and trusted support.",
            "about_text": "Website Image Shop helps families discover essentials with practical offers and consistent support every week.",
            "contact_phone": "+92-300-4444444",
            "contact_whatsapp": "+92-300-4444444",
            "sections": [
                {
                    "id": "missing-image-url",
                    "type": "image",
                    "title": "Missing Image URL",
                    "subtitle": None,
                    "content": None,
                    "image_url": None,
                    "image_alt": "No image URL provided",
                    "product_names": [],
                }
            ],
        },
    )
    assert missing_image_url_response.status_code == 422
    assert "image_url" in str(missing_image_url_response.json()["detail"])


def test_website_data_is_scoped_per_tenant() -> None:
    with TestClient(app) as client_a:
        verified_signup(client_a, password="WebsitePass123", shop_slug="website-a", email="owner@website-a.com")

        update_a = client_a.put(
            "/api/v1/website/config",
            json={
                "website_title": "Website A Title",
                "hero_title": "Website A Hero",
                "hero_subtitle": "Tenant A website highlights daily essentials and trusted service.",
                "about_text": "Tenant A serves customers with reliable products, careful quality checks, and practical pricing for households.",
                "contact_phone": "+92-300-2222222",
                "contact_whatsapp": "+92-300-2222222",
                "sections": [
                    {
                        "id": "tenant-a-products",
                        "type": "products",
                        "title": "Tenant A Products",
                        "subtitle": None,
                        "content": None,
                        "cta_label": None,
                        "cta_href": None,
                        "product_names": ["Tenant A Item 1"],
                    }
                ],
            },
        )
        assert update_a.status_code == 200

    with TestClient(app) as client_b:
        verified_signup(client_b, password="WebsitePass123", shop_slug="website-b", email="owner@website-b.com")

        config_b = client_b.get("/api/v1/website/config")
        assert config_b.status_code == 200
        assert config_b.json()["website_title"] != "Website A Title"

    with TestClient(app) as client_a_again:
        login_a = client_a_again.post(
            "/api/v1/auth/login",
            json={
                "shop_slug": "website-a",
                "email": "owner@website-a.com",
                "password": "WebsitePass123",
            },
        )
        assert login_a.status_code == 200

        config_a_again = client_a_again.get("/api/v1/website/config")
        assert config_a_again.status_code == 200
        assert config_a_again.json()["website_title"] == "Website A Title"
