const map = L.map("map");

L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxZoom: 19,
  attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
}).addTo(map);

const bounds = L.latLngBounds([]);

for (const point of MAP_POINTS) {
  const position = [point.lat, point.lng];
  bounds.extend(position);

  const popup = document.createElement("div");
  const link = document.createElement("a");
  link.href = `/cars/${point.id}`;
  link.textContent = point.title;

  const price = document.createElement("div");
  price.textContent = `${point.price} ₺ / day`;
  popup.append(link, price);

  L.marker(position).addTo(map).bindPopup(popup);
}

if (MAP_POINTS.length > 0) {
  map.fitBounds(bounds, { padding: [45, 45], maxZoom: 15 });
} else {
  map.setView([39.0, 35.0], 6);
}
