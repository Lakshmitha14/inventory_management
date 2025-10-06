from flask import Flask, render_template, redirect, url_for, request, flash
from models import db, Product, Location, ProductMovement
import sys, traceback

app = Flask(__name__)
app.config['SECRET_KEY'] = 'dev-secret'    # change in production
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///inventory.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

# Guard forms import so failures are visible and actionable
try:
    from forms import ProductForm, LocationForm, MovementForm
except Exception:
    traceback.print_exc()
    print("\nERROR: Failed to import forms.py.")
    print("If you used wtforms/flask_wtf, install them in your venv:")
    print("  pip install wtforms flask-wtf")
    print("Or use the provided dependency-free forms.py (already included).")
    print("Alternatively pin Werkzeug to a compatible version:")
    print("  pip install 'Werkzeug==2.2.3'")
    sys.exit(1)

# create_tables will be invoked explicitly on startup
def create_tables():
    db.create_all()

# Home
@app.route('/')
def index():
    return redirect(url_for('products'))

# ----- Products -----
@app.route('/products')
def products():
    items = Product.query.order_by(Product.product_id).all()
    return render_template('products_list.html', items=items)

@app.route('/product/add', methods=['GET','POST'])
def product_add():
    form = ProductForm()
    if form.validate_on_submit():
        p = Product(product_id=form.product_id.data.strip(), name=form.name.data.strip())
        db.session.add(p)
        try:
            db.session.commit()
            flash('Product added.', 'success')
            return redirect(url_for('products'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error: {e}', 'danger')
    return render_template('product_form.html', form=form, edit=False)

@app.route('/product/edit/<product_id>', methods=['GET','POST'])
def product_edit(product_id):
    p = Product.query.get_or_404(product_id)
    form = ProductForm(obj=p)
    if form.validate_on_submit():
        p.name = form.name.data.strip()
        db.session.commit()
        flash('Product updated.', 'success')
        return redirect(url_for('products'))
    return render_template('product_form.html', form=form, edit=True)

# ----- Locations -----
@app.route('/locations')
def locations():
    items = Location.query.order_by(Location.location_id).all()
    return render_template('locations_list.html', items=items)

@app.route('/location/add', methods=['GET','POST'])
def location_add():
    form = LocationForm()
    if form.validate_on_submit():
        l = Location(location_id=form.location_id.data.strip(), name=form.name.data.strip())
        db.session.add(l)
        try:
            db.session.commit()
            flash('Location added.', 'success')
            return redirect(url_for('locations'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error: {e}', 'danger')
    return render_template('location_form.html', form=form, edit=False)

@app.route('/location/edit/<location_id>', methods=['GET','POST'])
def location_edit(location_id):
    l = Location.query.get_or_404(location_id)
    form = LocationForm(obj=l)
    if form.validate_on_submit():
        l.name = form.name.data.strip()
        db.session.commit()
        flash('Location updated.', 'success')
        return redirect(url_for('locations'))
    return render_template('location_form.html', form=form, edit=True)

# ----- Movements -----
def _populate_movement_form_choices(form):
    form.product_id.choices = [(p.product_id, f"{p.product_id} - {p.name}") for p in Product.query.order_by(Product.product_id).all()]
    locs = [('', '---')] + [(loc.location_id, f"{loc.location_id} - {loc.name}") for loc in Location.query.order_by(Location.location_id).all()]
    form.from_location.choices = locs
    form.to_location.choices = locs

@app.route('/movements')
def movements():
    items = ProductMovement.query.order_by(ProductMovement.timestamp.desc()).all()
    return render_template('movements_list.html', items=items)

@app.route('/movement/add', methods=['GET','POST'])
def movement_add():
    form = MovementForm()
    _populate_movement_form_choices(form)
    if form.validate_on_submit():
        ts = form.timestamp.data or datetime.utcnow()
        from_loc = form.from_location.data or None
        to_loc = form.to_location.data or None
        # allow either from or to to be empty per spec
        m = ProductMovement(
            movement_id=form.movement_id.data.strip(),
            timestamp=ts,
            from_location=from_loc,
            to_location=to_loc,
            product_id=form.product_id.data,
            qty=form.qty.data
        )
        db.session.add(m)
        try:
            db.session.commit()
            flash('Movement recorded.', 'success')
            return redirect(url_for('movements'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error: {e}', 'danger')
    return render_template('movement_form.html', form=form, edit=False)

@app.route('/movement/edit/<movement_id>', methods=['GET','POST'])
def movement_edit(movement_id):
    m = ProductMovement.query.get_or_404(movement_id)
    form = MovementForm(obj=m)
    _populate_movement_form_choices(form)
    if request.method == 'GET':
        # set timestamp value for form
        form.timestamp.data = m.timestamp
        form.from_location.data = m.from_location or ''
        form.to_location.data = m.to_location or ''
        form.product_id.data = m.product_id
    if form.validate_on_submit():
        m.timestamp = form.timestamp.data or m.timestamp
        m.from_location = form.from_location.data or None
        m.to_location = form.to_location.data or None
        m.product_id = form.product_id.data
        m.qty = form.qty.data
        db.session.commit()
        flash('Movement updated.', 'success')
        return redirect(url_for('movements'))
    return render_template('movement_form.html', form=form, edit=True)

# ----- Report: balance -----
from sqlalchemy import func, case

@app.route('/report/balance')
def report_balance():
    # Approach: For every product-location pair compute net qty = IN - OUT
    # IN: sum(qty) where to_location == location
    # OUT: sum(qty) where from_location == location
    # We compute using subqueries via SQLAlchemy.

    # Get all products and locations for the grid
    products = Product.query.order_by(Product.product_id).all()
    locations = Location.query.order_by(Location.location_id).all()

    # Build net balances: query per product-location using SUM with conditional aggregation
    # We'll fetch movements and then aggregate in Python for clarity (works fine for small datasets)
    movements = ProductMovement.query.all()
    # initialize dict (product_id -> location_id -> qty)
    balances = {}
    for p in products:
        balances[p.product_id] = {loc.location_id: 0 for loc in locations}

    for m in movements:
        pid = m.product_id
        q = int(m.qty)
        if m.to_location:
            # incoming to that location
            if pid in balances and m.to_location in balances[pid]:
                balances[pid][m.to_location] += q
        if m.from_location:
            # outgoing from that location
            if pid in balances and m.from_location in balances[pid]:
                balances[pid][m.from_location] -= q

    # build rows for template: only show non-zero rows (or show zeros if you prefer)
    rows = []
    for p in products:
        for loc in locations:
            qty = balances[p.product_id][loc.location_id]
            # show zeros too to present grid. If you want only non-zero, skip qty==0
            rows.append({'product': p, 'location': loc, 'qty': qty})

    return render_template('report_balance.html', rows=rows, products=products, locations=locations)

if __name__ == '__main__':
    HOST = '127.0.0.1'   # change to '0.0.0.0' to accept external connections
    PORT = 5000
    print(f"Starting Flask app -> http://{HOST}:{PORT}/")
    print("Open in browser and visit: /products  /locations  /movements  /report/balance")
    # ensure DB tables exist before handling requests
    with app.app_context():
        create_tables()
    app.run(host=HOST, port=PORT, debug=True)
    app.run(host=HOST, port=PORT, debug=True)
