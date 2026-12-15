def test_unknown_url_shows_not_found_page(client):
    response = client.get("/does-not-exist")
    assert response.status_code == 404
    assert "Page not found" in response.text
    assert "text/html" in response.headers["content-type"]


def test_missing_record_shows_not_found_page(client):
    response = client.get("/cars/99999")
    assert response.status_code == 404
    assert "Page not found" in response.text


def test_customer_on_fleet_shows_access_denied(client, make_user, login):
    login(make_user("customer"))
    response = client.get("/fleet")
    assert response.status_code == 403
    assert "Access denied" in response.text


def test_other_status_shows_framework_detail(client):
    response = client.delete("/cars")
    assert response.status_code == 405
    assert "Method Not Allowed" in response.text
    assert "GET" in response.headers["allow"]
