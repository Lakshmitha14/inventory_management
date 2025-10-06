"""Seed the inventory DB with sample products, locations and movements."""
from flask import Flask
from models import db, Product, Location, ProductMovement
from datetime import datetime, timedelta
import random
import argparse
import sys
import os

# Create a minimal Flask app here instead of importing app.py.
# This avoids importing forms.py (and flask_wtf) when running the seeder.
app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///inventory.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize the SQLAlchemy instance from models with this local app
db.init_app(app)

def seed_data():
    with app.app_context():
        db.create_all()

        # clear existing
        ProductMovement.query.delete()
        Product.query.delete()
        Location.query.delete()
        db.session.commit()

        # products
        products = [
            Product(product_id='P-A', name='Product A'),
            Product(product_id='P-B', name='Product B'),
            Product(product_id='P-C', name='Product C'),
            Product(product_id='P-D', name='Product D'),
        ]
        db.session.add_all(products)

        # locations
        locations = [
            Location(location_id='L-X', name='Warehouse X'),
            Location(location_id='L-Y', name='Warehouse Y'),
            Location(location_id='L-Z', name='Warehouse Z'),
        ]
        db.session.add_all(locations)
        db.session.commit()

        # create ~20 movements: mix of in, out and transfers
        movement_list = []
        base_time = datetime.utcnow()
        for i in range(1, 21):
            pid = random.choice(products).product_id
            # decide movement type: 0 = inbound (to only), 1 = outbound (from only), 2 = transfer (from->to)
            typ = random.choices([0,1,2], weights=[3,2,5])[0]
            qty = random.randint(1, 20)
            if typ == 0:
                # inbound to a location
                to_loc = random.choice(locations).location_id
                m = ProductMovement(movement_id=f"M-{i:03}", timestamp=base_time + timedelta(minutes=i),
                                    from_location=None, to_location=to_loc, product_id=pid, qty=qty)
            elif typ == 1:
                # outbound
                from_loc = random.choice(locations).location_id
                m = ProductMovement(movement_id=f"M-{i:03}", timestamp=base_time + timedelta(minutes=i),
                                    from_location=from_loc, to_location=None, product_id=pid, qty=qty)
            else:
                # transfer
                locs = random.sample(locations, 2)
                m = ProductMovement(movement_id=f"M-{i:03}", timestamp=base_time + timedelta(minutes=i),
                                    from_location=locs[0].location_id, to_location=locs[1].location_id,
                                    product_id=pid, qty=qty)
            movement_list.append(m)

        db.session.add_all(movement_list)
        db.session.commit()
        print("Seed data inserted.")
        products_count = Product.query.count()
        locations_count = Location.query.count()
        movements_count = ProductMovement.query.count()
        print(f"Products: {products_count}, Locations: {locations_count}, Movements: {movements_count}")
        # return counts so callers (or tests) can inspect results
        return {"products": products_count, "locations": locations_count, "movements": movements_count}

def show_sample_data(limit=5, out=None):
    """Print or write a short sample of current DB rows (products, locations, most recent movements)."""
    lines = []
    db_path = None
    # derive sqlite file path if using sqlite URI
    uri = app.config.get('SQLALCHEMY_DATABASE_URI', '')
    if uri.startswith('sqlite:///'):
        db_path = os.path.abspath(uri.replace('sqlite:///', ''))
    lines.append(f"DB file: {db_path or uri}")

    prods = Product.query.order_by(Product.product_id).all()
    locs = Location.query.order_by(Location.location_id).all()
    moves = ProductMovement.query.order_by(ProductMovement.timestamp.desc()).limit(limit).all()

    lines.append(f"Products ({len(prods)}):")
    for p in prods[:limit]:
        lines.append(f"  {p.product_id} | {p.name}")

    lines.append(f"Locations ({len(locs)}):")
    for l in locs[:limit]:
        lines.append(f"  {l.location_id} | {l.name}")

    lines.append(f"Last {len(moves)} Movements:")
    for m in moves:
        lines.append(f"  {m.movement_id} | {m.timestamp} | {m.product_id} | from={m.from_location} to={m.to_location} qty={m.qty}")

    output = "\n".join(lines)
    if out:
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(output)
        print(f"Sample data written to: {out}")
    else:
        print(output)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Seed DB and optionally show or save sample output.")
    parser.add_argument("--commands", action="store_true", help="Print verbose commands and where to run them (no seeding).")
    parser.add_argument("--guide", action="store_true", help="Print a short, numbered guide of exact commands (no seeding).")
    parser.add_argument("--show", action="store_true", help="After seeding, print a short sample of DB rows to terminal.")
    parser.add_argument("--out", metavar="FILE", help="After seeding, write sample output to FILE (text).")
    args = parser.parse_args()

    def print_commands():
        project_dir = r"d:\inventory_management_web_application"
        cmds = [
            f"cd {project_dir}",
            "# (optional) create and activate a virtual environment:",
            r"python -m venv venv",
            r"venv\Scripts\activate        # Windows",
            r"source venv/bin/activate     # macOS / Linux",
            "# install dependencies (if you have requirements.txt):",
            r"pip install -r requirements.txt",
            "# or at minimum install Flask and SQLAlchemy:",
            r"pip install Flask SQLAlchemy",
            "# run the seeder:",
            r"python seed_data.py",
            "# or to just print these commands (instead of seeding):",
            r"python seed_data.py --commands",
        ]
        print("\n".join(cmds))

    def print_guide():
        # Very short, numbered steps for most users (Windows and macOS/Linux)
        guide_lines = [
            "1) Open terminal and go to project folder:",
            r"   cd d:\inventory_management_web_application",
            "2) (Windows) create & activate venv:",
            r"   python -m venv venv",
            r"   venv\\Scripts\\activate",
            "   (macOS/Linux) create & activate venv:",
            r"   python3 -m venv venv",
            r"   source venv/bin/activate",
            "3) Install deps (if you have requirements.txt):",
            r"   pip install -r requirements.txt",
            "   or minimally:",
            r"   pip install Flask SQLAlchemy",
            "4) Run the seeder:",
            r"   python seed_data.py",
            "That's it — you should see 'Seed data inserted.' and counts.",
        ]
        print("\n".join(guide_lines))

    if args.guide:
        print_guide()
        sys.exit(0)

    if args.commands:
        print_commands()
        sys.exit(0)

    try:
        result = seed_data()
        print("Seeding finished:", result)
        # optional: show sample data or save to file
        if args.show or args.out:
            # provide a default filename if --out used without path
            out_file = args.out
            if out_file and not os.path.isabs(out_file):
                out_file = os.path.join(os.getcwd(), out_file)
            # ensure output directory exists when writing to file
            if out_file:
                out_dir = os.path.dirname(out_file)
                if out_dir:
                    os.makedirs(out_dir, exist_ok=True)
            # run sample display inside an application context
            with app.app_context():
                show_sample_data(limit=5, out=out_file)
    except Exception as e:
        import traceback
        traceback.print_exc()
        print("Seeding failed:", e)
