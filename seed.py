from app import app
from models import Product, User, db


def seed_data():
    with app.app_context():
        db.create_all()

        if not User.query.filter_by(email="admin@pharmacy.com").first():
            admin = User(name="Admin", email="admin@pharmacy.com", is_admin=True)
            admin.set_password("admin123")
            db.session.add(admin)

        samples = [
            {
                "name": "Paracetamol 500mg",
                "description": "Pain and fever relief tablets.",
                "price": 2.99,
                "stock": 120,
                "image": "https://images.unsplash.com/photo-1584017911766-d451b3d0e843?auto=format&fit=crop&w=1000&q=80",
            },
            {
                "name": "Vitamin C Tablets",
                "description": "Daily immunity support supplement.",
                "price": 5.49,
                "stock": 85,
                "image": "https://images.unsplash.com/photo-1579165466949-3180a3d056d5?auto=format&fit=crop&w=1000&q=80",
            },
            {
                "name": "Cough Syrup",
                "description": "Soothes dry cough and throat irritation.",
                "price": 4.75,
                "stock": 60,
                "image": "https://images.unsplash.com/photo-1628771065518-0d82f1938462?auto=format&fit=crop&w=1000&q=80",
            },
            {
                "name": "Hand Sanitizer",
                "description": "Alcohol-based sanitizer for hygiene.",
                "price": 3.2,
                "stock": 200,
                "image": "https://images.unsplash.com/photo-1584483766114-2cea6facdf57?auto=format&fit=crop&w=1000&q=80",
            },
            {
                "name": "Digital Thermometer",
                "description": "Quick and accurate temperature checks.",
                "price": 8.99,
                "stock": 40,
                "image": "https://images.unsplash.com/photo-1584367369853-8c5f6f65f475?auto=format&fit=crop&w=1000&q=80",
            },
            {
                "name": "Calcium Capsules",
                "description": "Bone health support capsules.",
                "price": 6.8,
                "stock": 70,
                "image": "https://images.unsplash.com/photo-1607619056574-7b8d3ee536b2?auto=format&fit=crop&w=1000&q=80",
            },
        ]

        for data in samples:
            product = Product.query.filter_by(name=data["name"]).first()
            if not product:
                db.session.add(Product(**data))
            elif not product.image:
                product.image = data["image"]

        db.session.commit()
        print("Database seeded successfully.")


if __name__ == "__main__":
    seed_data()
