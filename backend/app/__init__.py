from flask import Flask
from flask_cors import CORS
from sqlalchemy import inspect, text

from .config import Config
from .extensions import db, migrate
from .routes.inventory import inventory_bp
from .routes.orders import orders_bp
from .routes.records import records_bp
from .routes.suppliers import suppliers_bp
from .seed import seed_data


def _migrate_snapshots():
    insp = inspect(db.engine)
    cols = {c["name"] for c in insp.get_columns("purchase_order_items")}
    new_cols = [
        "ingredient_name_snapshot",
        "ingredient_unit_snapshot",
        "supplier_name_snapshot",
    ]
    if not all(c in cols for c in new_cols):
        with db.engine.connect() as conn:
            if "ingredient_name_snapshot" not in cols:
                conn.execute(
                    text(
                        "ALTER TABLE purchase_order_items ADD COLUMN "
                        "ingredient_name_snapshot VARCHAR(80) NOT NULL DEFAULT ''"
                    )
                )
            if "ingredient_unit_snapshot" not in cols:
                conn.execute(
                    text(
                        "ALTER TABLE purchase_order_items ADD COLUMN "
                        "ingredient_unit_snapshot VARCHAR(20) NOT NULL DEFAULT ''"
                    )
                )
            if "supplier_name_snapshot" not in cols:
                conn.execute(
                    text(
                        "ALTER TABLE purchase_order_items ADD COLUMN "
                        "supplier_name_snapshot VARCHAR(100)"
                    )
                )
            conn.commit()

    from .models import Ingredient, PurchaseOrderItem, Supplier

    rows = PurchaseOrderItem.query.filter(
        PurchaseOrderItem.ingredient_name_snapshot == ""
    ).all()
    for row in rows:
        ing = Ingredient.query.get(row.ingredient_id)
        supplier = None
        if row.order:
            supplier = Supplier.query.get(row.order.supplier_id)
        if ing:
            row.ingredient_name_snapshot = ing.name
            row.ingredient_unit_snapshot = ing.unit
        if supplier:
            row.supplier_name_snapshot = supplier.name
    if rows:
        db.session.commit()


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    Config.DATA_DIR.mkdir(parents=True, exist_ok=True)

    CORS(app)
    db.init_app(app)
    migrate.init_app(app, db)

    app.register_blueprint(inventory_bp, url_prefix="/api/inventory")
    app.register_blueprint(orders_bp, url_prefix="/api/orders")
    app.register_blueprint(suppliers_bp, url_prefix="/api/suppliers")
    app.register_blueprint(records_bp, url_prefix="/api/records")

    @app.get("/api/health")
    def health_check():
        return {"status": "ok"}

    with app.app_context():
        db.create_all()
        _migrate_snapshots()
        seed_data()

    return app
