CREATE TABLE IF NOT EXISTS shipments (
    id TEXT PRIMARY KEY, carrier TEXT, origin TEXT, destination TEXT,
    dispatch TEXT, delivered TEXT, status TEXT, pallets INTEGER, customer TEXT, promised TEXT
);
INSERT OR IGNORE INTO shipments VALUES
('SHP-1042','Meridian','Pune','Bengaluru','2026-01-07',NULL,'Delayed',4,'Lotus Stores','2026-01-08T18:00'),
('SHP-1043','Meridian','Pune','Chennai','2025-12-29','2026-01-02','Delivered',2,'Coast Retail','2026-01-02T16:00'),
('SHP-1044','Deccan','Nashik','Mumbai','2026-01-08',NULL,'In transit',3,'Metro Market','2026-01-09T09:00');
CREATE TABLE IF NOT EXISTS scans (id TEXT PRIMARY KEY, shipment TEXT, stamp TEXT, location TEXT, remark TEXT);
INSERT OR IGNORE INTO scans VALUES
('EV-11','SHP-1042','2026-01-07T09:15','Pune','Departed origin'),
('EV-12','SHP-1042','2026-01-08T08:10','Satara','Vehicle held for repair'),
('EV-21','SHP-1043','2026-01-02T14:20','Chennai','Delivery signed with carton damage exception'),
('EV-31','SHP-1044','2026-01-08T04:00','Nashik','Departed origin');
CREATE TABLE IF NOT EXISTS incidents (id TEXT PRIMARY KEY, shipment TEXT, kind TEXT, note TEXT);
INSERT OR IGNORE INTO incidents VALUES
('INC-11','SHP-1042','breakdown','Driver confirmed axle failure. Repair estimate adds 18 hours.'),
('INC-21','SHP-1043','damage','Two cartons crushed. Signed delivery exception and photos on file.');
CREATE TABLE IF NOT EXISTS routes (id TEXT PRIMARY KEY, shipment TEXT, operator TEXT, slots INTEGER, base_fee INTEGER, per_pallet INTEGER, hours_saved INTEGER);
INSERT OR IGNORE INTO routes VALUES
('R-208','SHP-1042','Deccan Express',6,1200,300,14),
('R-209','SHP-1042','Meridian Relay',3,800,200,9);
CREATE TABLE IF NOT EXISTS actions (id TEXT PRIMARY KEY, shipment TEXT, kind TEXT, detail TEXT, UNIQUE(shipment, kind));
CREATE TABLE IF NOT EXISTS damage_packets (shipment TEXT PRIMARY KEY, signed_receipt TEXT, photo TEXT);
INSERT OR IGNORE INTO damage_packets VALUES ('SHP-1043','POD-21','PHOTO-21');
