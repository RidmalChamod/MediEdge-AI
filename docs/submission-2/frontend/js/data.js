/* Sample records for the prototype. Names, IDs and phone numbers are made up. */
window.DATA = {
  staff: [
    { name: "Nimal Perera", id: "PM-0417" }, { name: "Kasuni Silva", id: "PM-0388" }, { name: "Tharindu Fernando", id: "PM-0452" },
    { name: "Fathima Rizvi", id: "PM-0291" }, { name: "Suresh Kumar", id: "PM-0503" }, { name: "Dilani Jayawardena", id: "PM-0356" },
    { name: "Ruwan Bandara", id: "PM-0274" }, { name: "Nisha Rajendran", id: "PM-0419" }
  ],
  ambulances: [
    { name: "AMB-12", id: "Borella station" }, { name: "AMB-07", id: "Maradana station" }, { name: "AMB-21", id: "Kirulapone station" },
    { name: "AMB-15", id: "Dematagoda station" }, { name: "AMB-03", id: "Wellawatte station" }
  ],
  hospitals: [
    { name: "National Hospital of Sri Lanka · Accident Service (Gate 1)", km: 2.4, min: 7, phone: "sample number" },
    { name: "Sri Jayewardenepura General Hospital · Emergency Unit", km: 6.7, min: 16, phone: "sample number" },
    { name: "Colombo South Teaching Hospital · Emergency Unit", km: 8.1, min: 19, phone: "sample number" },
    { name: "1990 Suwa Seriya control room", km: null, min: null, phone: "1990" }
  ]
};

/* Example results table for "All trips". Illustrative numbers only. */
window.TRIPS = [
  ["Borella → NHSL", 3.6, 5, 0, 100, 208], ["Maradana → NHSL", 2.9, 4, 0, 100, 171], ["Kirulapone → NHSL", 5.8, 7, 0, 100, 296],
  ["Dematagoda → NHSL", 4.1, 5, 0, 100, 219], ["Wellawatte → NHSL", 6.4, 8, 3, 88, 334], ["Borella → Kalubowila", 8.0, 9, 0, 100, 402],
  ["Maradana → NHSL", 3.1, 4, 0, 100, 163], ["Kirulapone → NHSL", 5.5, 6, 0, 100, 257], ["Borella → NHSL", 3.7, 5, 0, 100, 231],
  ["Dematagoda → NHSL", 4.3, 6, 0, 100, 244], ["Wellawatte → NHSL", 6.1, 7, 0, 100, 312], ["Maradana → NHSL", 2.8, 4, 0, 100, 158]
];
