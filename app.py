from flask import Flask, render_template, request, jsonify, session
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import sqlite3, os, secrets

BASE=os.path.dirname(os.path.abspath(__file__))
DB=os.environ.get("DIVINE_ELECT_DB",os.path.join(BASE,"data","divine_elect.db"))
app=Flask(__name__)
app.secret_key=os.environ.get("SECRET_KEY") or secrets.token_hex(32)
CATEGORIES={
"BODY ELECTRICAL":["Power windows","Central locking","Side mirrors","Headlights","Tail lights","Brake lights","Turn signals","Interior lights","Instrument cluster","Wipers","Horn","Power seats","Sunroof"],
"ENGINE":["Engine control system","Crankshaft position sensor","Camshaft position sensor","Mass airflow sensor","MAP sensor","Throttle position sensor","Oxygen sensors","Coolant temperature sensor","Injectors","Ignition coils","Fuel pump circuit","Engine ECU","Starter motor","Alternator"],
"TRANSMISSION":["Transmission control module","Gear selector switch","Transmission range sensor","Shift solenoids","Speed sensors","Transmission wiring harness"],
"BRAKE":["ABS system","ABS control module","Wheel speed sensors","Brake pedal switch","Traction control","Stability control"],
"STEERING":["Electric power steering","Steering angle sensor","Torque sensor","Steering control module"],
"HVAC":["Air conditioning compressor","Blower motor","Blower resistor","Climate control module","Cabin temperature sensor","Refrigerant pressure sensor"],
"SRS / AIRBAG":["Airbag control module","Driver airbag","Passenger airbag","Side airbags","Curtain airbags","Crash sensors"],
"CAN / NETWORK":["CAN High","CAN Low","LIN communication","Gateway module","Diagnostic communication circuits"],
"SECURITY":["Immobilizer","Smart key system","Keyless entry","Ignition authorization"],
"FUSE BOX AND POWER DISTRIBUTION":["Engine compartment fuse box","Interior fuse box","Main relay box","Power distribution box","Fusible links","Ground distribution","Battery connections"]}
BRANDS=['Acura','Alfa Romeo','Audi','BAIC','Bentley','BMW','BYD','Cadillac','Chery','Chevrolet','Chrysler','Citroën','Dacia','Daewoo','Daihatsu','Dodge','Dongfeng','Ferrari','Fiat','Ford','Geely','Genesis','GMC','Great Wall','Haval','Honda','Hongqi','Hummer','Hyundai','Infiniti','Isuzu','Jaguar','Jeep','Kia','Lamborghini','Land Rover','Lexus','Lincoln','Lotus','Mahindra','Maserati','Mazda','McLaren','Mercedes-Benz','Mini','Mitsubishi','Nissan','Opel','Peugeot','Porsche','Proton','Renault','Rolls-Royce','Rover','Saab','Škoda','Smart','Subaru','Suzuki','Tata','Tesla','Toyota','Volkswagen','Volvo','Wuling','XPeng']
def db():
 os.makedirs(os.path.dirname(DB),exist_ok=True); c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; c.execute("PRAGMA foreign_keys=ON"); return c
def init_db():
 with db() as c:
  c.executescript("""
  CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,username TEXT UNIQUE,password_hash TEXT,role TEXT DEFAULT 'user');
  CREATE TABLE IF NOT EXISTS manufacturers(id INTEGER PRIMARY KEY,name TEXT UNIQUE,logo_url TEXT,country TEXT,active INTEGER DEFAULT 1);
  CREATE TABLE IF NOT EXISTS models(id INTEGER PRIMARY KEY,manufacturer_id INTEGER REFERENCES manufacturers(id) ON DELETE CASCADE,name TEXT,image_url TEXT,UNIQUE(manufacturer_id,name));
  CREATE TABLE IF NOT EXISTS generations(id INTEGER PRIMARY KEY,model_id INTEGER REFERENCES models(id) ON DELETE CASCADE,name TEXT,start_year INTEGER,end_year INTEGER);
  CREATE TABLE IF NOT EXISTS configurations(id INTEGER PRIMARY KEY,generation_id INTEGER REFERENCES generations(id) ON DELETE CASCADE,year INTEGER,engine TEXT,transmission TEXT,market TEXT);
  CREATE TABLE IF NOT EXISTS systems(id INTEGER PRIMARY KEY,configuration_id INTEGER REFERENCES configurations(id) ON DELETE CASCADE,category TEXT,availability TEXT DEFAULT 'UNKNOWN',notes TEXT);
  CREATE TABLE IF NOT EXISTS components(id INTEGER PRIMARY KEY,system_id INTEGER REFERENCES systems(id) ON DELETE CASCADE,name TEXT,description TEXT,location TEXT,image_url TEXT,verification_status TEXT DEFAULT 'NOT VERIFIED');
  CREATE TABLE IF NOT EXISTS connectors(id INTEGER PRIMARY KEY,component_id INTEGER REFERENCES components(id) ON DELETE CASCADE,connector_id TEXT,pin_count INTEGER,view_orientation TEXT,shape_notes TEXT);
  CREATE TABLE IF NOT EXISTS pins(id INTEGER PRIMARY KEY,connector_id INTEGER REFERENCES connectors(id) ON DELETE CASCADE,pin_number TEXT,wire_colour TEXT,function TEXT,voltage TEXT,ground TEXT,signal TEXT,destination TEXT,verification_status TEXT DEFAULT 'NOT VERIFIED');
  CREATE TABLE IF NOT EXISTS diagrams(id INTEGER PRIMARY KEY,configuration_id INTEGER REFERENCES configurations(id),component_id INTEGER REFERENCES components(id),title TEXT,file_url TEXT,source_name TEXT,revision TEXT,licence_status TEXT,verification_status TEXT DEFAULT 'NOT VERIFIED');
  """)
  if not c.execute("SELECT 1 FROM users WHERE username='admin'").fetchone():
   c.execute("INSERT INTO users(username,password_hash,role) VALUES(?,?,?)",("admin",generate_password_hash(os.environ.get("ADMIN_PASSWORD","ChangeMe123!")),"admin"))
  for b in BRANDS:c.execute("INSERT OR IGNORE INTO manufacturers(name) VALUES(?)",(b,))
init_db()
def admin(fn):
 @wraps(fn)
 def w(*a,**k):
  if session.get("role")!="admin":return jsonify(error="Administrator login required"),401
  return fn(*a,**k)
 return w
@app.get("/healthz")
def healthz():return jsonify(status="ok",app="DIVINE ELECT")
@app.get("/")
def home():return render_template("index.html")
@app.get("/api/brands")
def brands():
 q=request.args.get("q",""); 
 with db() as c:r=c.execute("SELECT id,name,logo_url,country FROM manufacturers WHERE active=1 AND name LIKE ? ORDER BY name",(f"%{q}%",)).fetchall()
 return jsonify([dict(x) for x in r])
@app.get("/api/models/<int:bid>")
def models(bid):
 q=request.args.get("q","")
 with db() as c:r=c.execute("SELECT id,name,image_url FROM models WHERE manufacturer_id=? AND name LIKE ? ORDER BY name",(bid,f"%{q}%")).fetchall()
 return jsonify([dict(x) for x in r])
@app.get("/api/years/<int:mid>")
def years(mid):
 with db() as c:r=c.execute("SELECT g.id generation_id,g.name generation,g.start_year,g.end_year,c.id configuration_id,c.year,c.engine,c.transmission,c.market FROM generations g JOIN configurations c ON c.generation_id=g.id WHERE g.model_id=? ORDER BY c.year",(mid,)).fetchall()
 return jsonify([dict(x) for x in r])
@app.get("/api/index/<int:cid>")
def vehicle_index(cid):
 with db() as c:
  v=c.execute("SELECT c.*,g.name generation,m.name model,b.name brand FROM configurations c JOIN generations g ON g.id=c.generation_id JOIN models m ON m.id=g.model_id JOIN manufacturers b ON b.id=m.manufacturer_id WHERE c.id=?",(cid,)).fetchone()
  if not v:return jsonify(error="Vehicle configuration not found"),404
  s=c.execute("SELECT * FROM systems WHERE configuration_id=? ORDER BY category",(cid,)).fetchall()
 return jsonify(vehicle=dict(v),systems=[dict(x) for x in s],categories=list(CATEGORIES))
@app.get("/api/categories")
def categories():return jsonify(CATEGORIES)
@app.get("/api/components/<int:sid>")
def components(sid):
 with db() as c:r=c.execute("SELECT * FROM components WHERE system_id=? ORDER BY name",(sid,)).fetchall()
 return jsonify([dict(x) for x in r])
@app.get("/api/component/<int:pid>")
def component(pid):
 with db() as c:
  p=c.execute("SELECT cp.*,s.category,c.year,c.engine,c.transmission,m.name model,b.name brand FROM components cp JOIN systems s ON s.id=cp.system_id JOIN configurations c ON c.id=s.configuration_id JOIN generations g ON g.id=c.generation_id JOIN models m ON m.id=g.model_id JOIN manufacturers b ON b.id=m.manufacturer_id WHERE cp.id=?",(pid,)).fetchone()
  if not p:return jsonify(error="Component not found"),404
  cs=[]
  for x in c.execute("SELECT * FROM connectors WHERE component_id=?",(pid,)).fetchall():
   d=dict(x);d["pins"]=[dict(y) for y in c.execute("SELECT * FROM pins WHERE connector_id=? ORDER BY pin_number",(x["id"],)).fetchall()];cs.append(d)
  ds=[dict(x) for x in c.execute("SELECT * FROM diagrams WHERE component_id=?",(pid,)).fetchall()]
 return jsonify(component=dict(p),connectors=cs,diagrams=ds)
@app.get("/api/search")
def search():
 q=request.args.get("q","").strip()
 if len(q)<2:return jsonify([])
 like=f"%{q}%"
 with db() as c:r=c.execute("SELECT cp.id component_id,cp.name component,s.category,c.year,m.name model,b.name brand FROM components cp JOIN systems s ON s.id=cp.system_id JOIN configurations c ON c.id=s.configuration_id JOIN generations g ON g.id=c.generation_id JOIN models m ON m.id=g.model_id JOIN manufacturers b ON b.id=m.manufacturer_id WHERE cp.name LIKE ? UNION ALL SELECT NULL,category,category,NULL,NULL,NULL FROM systems WHERE category LIKE ? LIMIT 40",(like,like)).fetchall()
 return jsonify([dict(x) for x in r])
@app.post("/api/login")
def login():
 d=request.get_json(force=True)
 with db() as c:u=c.execute("SELECT * FROM users WHERE username=?",(d.get("username",""),)).fetchone()
 if not u or not check_password_hash(u["password_hash"],d.get("password","")):return jsonify(error="Invalid username or password"),401
 session.update(user_id=u["id"],username=u["username"],role=u["role"]);return jsonify(username=u["username"],role=u["role"])
@app.post("/api/logout")
def logout():session.clear();return jsonify(ok=True)
@app.get("/api/session")
def session_info():return jsonify(username=session.get("username"),role=session.get("role"))
@app.get("/api/admin/summary")
@admin
def summary():
 with db() as c:return jsonify({t:c.execute(f"SELECT COUNT(*) n FROM {t}").fetchone()["n"] for t in ["manufacturers","models","generations","configurations","systems","components","connectors","pins","diagrams","users"]})
@app.post("/api/admin/manufacturers")
@admin
def add_brand():
 d=request.get_json(force=True)
 try:
  with db() as c:x=c.execute("INSERT INTO manufacturers(name,logo_url,country) VALUES(?,?,?)",(d["name"].strip(),d.get("logo_url"),d.get("country")))
  return jsonify(id=x.lastrowid)
 except Exception:return jsonify(error="Manufacturer already exists or invalid"),409
@app.post("/api/admin/models")
@admin
def add_model():
 d=request.get_json(force=True)
 try:
  with db() as c:x=c.execute("INSERT INTO models(manufacturer_id,name,image_url) VALUES(?,?,?)",(d["manufacturer_id"],d["name"],d.get("image_url")))
  return jsonify(id=x.lastrowid)
 except Exception:return jsonify(error="Check manufacturer and model fields"),400
@app.post("/api/admin/configurations")
@admin
def add_config():
 d=request.get_json(force=True)
 try:
  with db() as c:
   x=c.execute("INSERT INTO generations(model_id,name,start_year,end_year) VALUES(?,?,?,?)",(d["model_id"],d.get("generation"),d.get("start_year"),d.get("end_year")));gid=x.lastrowid
   x=c.execute("INSERT INTO configurations(generation_id,year,engine,transmission,market) VALUES(?,?,?,?,?)",(gid,d["year"],d.get("engine"),d.get("transmission"),d.get("market")));cid=x.lastrowid
   for cat in CATEGORIES:c.execute("INSERT INTO systems(configuration_id,category,availability) VALUES(?,?,'UNKNOWN')",(cid,cat))
  return jsonify(generation_id=gid,configuration_id=cid)
 except Exception:return jsonify(error="Check model and configuration fields"),400
@app.post("/api/admin/components")
@admin
def add_component():
 d=request.get_json(force=True)
 try:
  with db() as c:x=c.execute("INSERT INTO components(system_id,name,description,location,image_url,verification_status) VALUES(?,?,?,?,?,?)",(d["system_id"],d["name"],d.get("description"),d.get("location"),d.get("image_url"),d.get("verification_status","NOT VERIFIED")))
  return jsonify(id=x.lastrowid)
 except Exception:return jsonify(error="Check system and component fields"),400
@app.post("/api/admin/connectors")
@admin
def add_connector():
 d=request.get_json(force=True)
 try:
  with db() as c:x=c.execute("INSERT INTO connectors(component_id,connector_id,pin_count,view_orientation,shape_notes) VALUES(?,?,?,?,?)",(d["component_id"],d.get("connector_id"),d.get("pin_count"),d.get("view_orientation"),d.get("shape_notes")))
  return jsonify(id=x.lastrowid)
 except Exception:return jsonify(error="Check component and connector fields"),400
@app.post("/api/admin/pins")
@admin
def add_pin():
 d=request.get_json(force=True)
 try:
  with db() as c:x=c.execute("INSERT INTO pins(connector_id,pin_number,wire_colour,function,voltage,ground,signal,destination,verification_status) VALUES(?,?,?,?,?,?,?,?,?)",(d["connector_id"],d["pin_number"],d.get("wire_colour"),d.get("function"),d.get("voltage"),d.get("ground"),d.get("signal"),d.get("destination"),d.get("verification_status","NOT VERIFIED")))
  return jsonify(id=x.lastrowid)
 except Exception:return jsonify(error="Check connector and pin fields"),400
@app.post("/api/admin/diagrams")
@admin
def add_diagram():
 d=request.get_json(force=True)
 try:
  with db() as c:x=c.execute("INSERT INTO diagrams(configuration_id,component_id,title,file_url,source_name,revision,licence_status,verification_status) VALUES(?,?,?,?,?,?,?,?)",(d.get("configuration_id"),d.get("component_id"),d["title"],d.get("file_url"),d.get("source_name"),d.get("revision"),d.get("licence_status"),d.get("verification_status","NOT VERIFIED")))
  return jsonify(id=x.lastrowid)
 except Exception:return jsonify(error="Check diagram fields"),400
@app.patch("/api/admin/systems/<int:sid>")
@admin
def update_system(sid):
 d=request.get_json(force=True);status=d.get("availability","UNKNOWN")
 if status not in {"UNKNOWN","CONFIRMED","NOT PRESENT","NOT APPLICABLE","IN REVIEW"}:return jsonify(error="Invalid availability status"),400
 with db() as c:x=c.execute("UPDATE systems SET availability=?,notes=? WHERE id=?",(status,d.get("notes"),sid))
 return (jsonify(ok=True) if x.rowcount else (jsonify(error="System not found"),404))
if __name__=="__main__":app.run(host="0.0.0.0",port=int(os.environ.get("PORT",5000)))
