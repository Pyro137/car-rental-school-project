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

if (MAP_BOUNDS !== null) {
  map.fitBounds(MAP_BOUNDS);
} else if (MAP_POINTS.length > 0) {
  map.fitBounds(bounds, { padding: [45, 45], maxZoom: 15 });
} else {
  map.setView([39.0, 35.0], 6);
}

const filterForm = document.getElementById("car-filters");
const clearArea = document.getElementById("clear-area");

document.getElementById("search-area").addEventListener("click", () => {
  const area = map.getBounds();
  filterForm.elements.south.value = area.getSouth();
  filterForm.elements.west.value = area.getWest();
  filterForm.elements.north.value = area.getNorth();
  filterForm.elements.east.value = area.getEast();
  filterForm.requestSubmit();
});

if (clearArea) {
  clearArea.addEventListener("click", (event) => {
    event.preventDefault();
    for (const name of ["south", "west", "north", "east"]) {
      filterForm.elements[name].value = "";
    }
    filterForm.requestSubmit();
  });
}
