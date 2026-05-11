from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from functools import wraps
from pymongo import MongoClient
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import re
import os

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'nove_luxury_secret_key_2026')

# MongoDB Connection
MONGO_URI = os.environ.get('MONGO_URI', 'mongodb+srv://jash6489:nove8494@nove.n6qm4mw.mongodb.net/?appName=nove')
client = MongoClient(MONGO_URI)
db = client['nove']
users_collection = db['users']

# Create indexes for better performance
try:
    users_collection.create_index('email', unique=True)
    users_collection.create_index('username', unique=True)
except:
    pass  # Index already exists


def get_current_user():
    if 'user_id' not in session:
        return None
    return {
        'username': session.get('username'),
        'email': session.get('email'),
        'role': session.get('role'),
        'first_name': session.get('first_name', ''),
        'last_name': session.get('last_name', ''),
        'phone': session.get('phone', ''),
        'dob': session.get('dob', '')
    }


def get_post_login_redirect(role):
    if role == 'Admin':
        return url_for('admin_dashboard')
    return url_for('customer_dashboard')


def template_exists(template_name):
    template_dir = app.template_folder or 'templates'
    if not os.path.isabs(template_dir):
        template_dir = os.path.join(app.root_path, template_dir)
    template_path = os.path.join(template_dir, template_name)
    return os.path.exists(template_path)


PRODUCT_STORIES = {
    'ember': {
        'name': 'Ember',
        'image': 'WhatsApp Image 2026-04-14 at 10.38.44.jpeg',
        'price': 'Rs. 21,900',
        'story_title': 'Ember by NOVE - The Story',
        'intro': 'Ember was born from fire. Not the loud kind - but the quiet, powerful glow that never fades.',
        'paragraphs': [
            'Inspired by the element of fire, Ember by NOVE represents strength, ambition, and inner confidence.',
            "It is designed for those who carry determination within them - the ones building, creating, and moving forward every day.",
            'Just like an ember, small yet powerful, this piece is minimal yet bold.',
            'Its structured silhouette reflects confidence. Its timeless design reflects resilience. Its purpose reflects conscious luxury.',
            'Crafted from eucalyptus-based vegan leather, Ember stands for a new kind of power - one that does not harm the planet but protects it.',
            'Because true strength is not just about standing out - it is about standing for something.'
        ],
        'highlights': ['Strength', 'Confidence', 'Conscious luxury']
    },
    'aqua': {
        'name': 'Aqua',
        'image': 'WhatsApp Image 2026-04-14 at 10.38.46 (1).jpeg',
        'price': 'Rs. 23,500',
        'story_title': 'Aqua by NOVE - The Story',
        'intro': 'Aqua was not just designed. It was inspired.',
        'paragraphs': [
            'It began with water - calm, powerful, and endlessly adaptable. Just like the modern woman. Always moving, always evolving, yet grounded in purpose.',
            'Aqua by NOVE represents flow. Flow between work and life. Flow between style and sustainability. Flow between luxury and responsibility.',
            'Crafted from eucalyptus-based vegan leather, Aqua carries more than essentials - it carries a mindset.',
            'A mindset that fashion can be elegant without harming the planet. That luxury can be conscious. That style can be timeless.',
            'Its clean silhouette mirrors still water. Its durability reflects the strength of oceans. Its minimal design captures the beauty of simplicity.',
            'Aqua is for the conscious mind.'
        ],
        'highlights': ['Flow', 'Adaptability', 'Sustainable elegance']
    },
    'aero': {
        'name': 'Aero',
        'image': 'WhatsApp Image 2026-04-14 at 10.38.47 (1).jpeg',
        'price': 'Rs. 19,900',
        'story_title': 'Aero by NOVE - The Story',
        'intro': 'Aero was inspired by air - light, effortless, and always in motion.',
        'paragraphs': [
            'Designed for those who move freely through their day, Aero by NOVE represents ease, clarity, and quiet confidence.',
            'It is for the modern individual who values simplicity, but never compromises on style.',
            'Light in feel, yet strong in purpose - just like air itself.',
            'Its sleek silhouette reflects effortless movement. Its minimal design reflects clarity. Its durability reflects unseen strength.',
            'Crafted from eucalyptus-based vegan leather, Aero carries more than essentials - it carries a conscious choice.',
            'A belief that fashion can be light on the planet while remaining timeless and luxurious.',
            'Aero is for the free-spirited mind. For those who move with intention.'
        ],
        'highlights': ['Freedom', 'Clarity', 'Lightness']
    },
    'terra': {
        'name': 'Terra',
        'image': 'WhatsApp Image 2026-04-14 at 10.38.46 (2).jpeg',
        'price': 'Rs. 24,200',
        'story_title': 'Terra by NOVE - The Story',
        'intro': 'Terra was inspired by earth - grounded, timeless, and quietly powerful.',
        'paragraphs': [
            'Rooted in nature, Terra by NOVE represents stability, strength, and mindful living.',
            'It is designed for those who move with purpose, who stay grounded while reaching for more.',
            'Just like the earth, Terra is dependable and enduring.',
            'Its structured silhouette reflects stability. Its minimal design reflects timeless elegance. Its durability reflects nature\'s quiet strength.',
            'Crafted from eucalyptus-based vegan leather, Terra stands for conscious luxury - where style meets sustainability, and fashion respects the planet it comes from.',
            'Terra is for the grounded mind. For those who choose thoughtfully. For those who believe true luxury is built to last.'
        ],
        'highlights': ['Stability', 'Mindful living', 'Timeless strength']
    }
}


PRODUCT_CATALOG = {
    'ember-shoulder': {
        'id': 'ember-shoulder',
        'name': 'Ember Shoulder',
        'category': 'Ember',
        'brand': 'Elemental Collection',
        'amount': 21900,
        'img': 'WhatsApp Image 2026-04-14 at 10.38.44.jpeg',
        'story': 'ember'
    },
    'ember-edition': {
        'id': 'ember-edition',
        'name': 'Ember Edition',
        'category': 'Ember',
        'brand': 'Elemental Collection',
        'amount': 22400,
        'img': 'WhatsApp Image 2026-04-14 at 10.38.45 (2).jpeg',
        'story': 'ember'
    },
    'aqua-crescent': {
        'id': 'aqua-crescent',
        'name': 'Aqua Crescent',
        'category': 'Aqua',
        'brand': 'Elemental Collection',
        'amount': 23500,
        'img': 'WhatsApp Image 2026-04-14 at 10.38.46.jpeg',
        'story': 'aqua'
    },
    'aqua-detail': {
        'id': 'aqua-detail',
        'name': 'Aqua Detail',
        'category': 'Aqua',
        'brand': 'Elemental Collection',
        'amount': 23900,
        'img': 'WhatsApp Image 2026-04-14 at 10.38.46 (1).jpeg',
        'story': 'aqua'
    },
    'azure-leather-tote': {
        'id': 'azure-leather-tote',
        'name': 'Azure Leather Tote',
        'category': 'Aqua',
        'brand': 'NOVE Luxe',
        'amount': 85500,
        'img': 'bag_blue.jpeg',
        'story': 'aqua'
    },
    'aero-drifter': {
        'id': 'aero-drifter',
        'name': 'Aero Drifter',
        'category': 'Aero',
        'brand': 'Elemental Collection',
        'amount': 19900,
        'img': 'WhatsApp Image 2026-04-14 at 10.38.47 (2).jpeg',
        'story': 'aero'
    },
    'aero-form': {
        'id': 'aero-form',
        'name': 'Aero Form',
        'category': 'Aero',
        'brand': 'Elemental Collection',
        'amount': 20400,
        'img': 'WhatsApp Image 2026-04-14 at 10.38.47 (1).jpeg',
        'story': 'aero'
    },
    'terra-satchel': {
        'id': 'terra-satchel',
        'name': 'Terra Satchel',
        'category': 'Terra',
        'brand': 'Elemental Collection',
        'amount': 24200,
        'img': 'WhatsApp Image 2026-04-14 at 10.38.47.jpeg',
        'story': 'terra'
    },
    'terra-bucket': {
        'id': 'terra-bucket',
        'name': 'Terra Bucket',
        'category': 'Terra',
        'brand': 'Elemental Collection',
        'amount': 24900,
        'img': 'WhatsApp Image 2026-04-14 at 10.38.46 (2).jpeg',
        'story': 'terra'
    },
    'pearl-white-satchel': {
        'id': 'pearl-white-satchel',
        'name': 'Pearl White Satchel',
        'category': 'Terra',
        'brand': 'NOVE Elegance',
        'amount': 68000,
        'img': 'bag_white.jpeg',
        'story': 'terra'
    },
    'emerald-crescent-hobo': {
        'id': 'emerald-crescent-hobo',
        'name': 'Emerald Crescent Hobo',
        'category': 'Ember',
        'brand': 'NOVE Signature',
        'amount': 72000,
        'img': 'bag_green.jpeg',
        'story': 'ember'
    }
}


def get_cart_items():
    cart = session.get('cart', [])
    items = []
    for entry in cart:
        product = PRODUCT_CATALOG.get(entry.get('id'))
        if not product:
            continue
        quantity = max(1, int(entry.get('quantity', 1)))
        item = dict(product)
        item['quantity'] = quantity
        items.append(item)
    return items


def save_cart_items(items):
    session['cart'] = [{'id': item['id'], 'quantity': int(item['quantity'])} for item in items]
    session.modified = True


def get_cart_totals(items):
    subtotal = sum(item['amount'] * item['quantity'] for item in items)
    shipping = 0 if subtotal == 0 or subtotal >= 50000 else 1200
    tax = round(subtotal * 0.18)
    total = subtotal + shipping + tax
    return {
        'subtotal': subtotal,
        'shipping': shipping,
        'tax': tax,
        'total': total
    }


def get_wishlist_items():
    wishlist = session.get('wishlist', [])
    items = []
    for product_id in wishlist:
        product = PRODUCT_CATALOG.get(product_id)
        if product:
            items.append(product)
    return items


def save_wishlist_items(items):
    session['wishlist'] = [item['id'] for item in items]
    session.modified = True


orders_collection = db['orders']

def get_orders(user_email=None):
    query = {}
    if user_email:
        query = {'customer.email': user_email}
    orders = list(orders_collection.find(query).sort('placed_at_raw', -1))
    for order in orders:
        order['_id'] = str(order['_id'])
    return orders


def save_order(order_record):
    orders_collection.insert_one(order_record)


def create_order_record(customer_info, payment_method, payment_details, items, totals):
    timestamp = datetime.utcnow()
    return {
        'order_id': f"NOVE-{timestamp.strftime('%Y%m%d%H%M%S')}",
        'placed_at': timestamp.strftime('%d %b %Y, %I:%M %p'),
        'placed_at_raw': timestamp,
        'status': 'Confirmed',
        'customer': customer_info,
        'payment_method': payment_method,
        'payment_details': payment_details,
        'items': items,
        'totals': totals
    }

# Login required decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login_page'))
        return f(*args, **kwargs)
    return decorated_function

# Admin required decorator
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login_page'))
        if session.get('role') != 'Admin':
            flash('Admin access required.', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
def index():
    user = get_current_user()
    return render_template('index.html', user=user)

@app.route('/login')
def login_page():
    if 'user_id' in session:
        return redirect(get_post_login_redirect(session.get('role')))
    return render_template('login.html')

@app.route('/api/login', methods=['POST'])
def api_login():
    """Login API endpoint"""
    data = request.get_json(silent=True) or {}
    email = data.get('email', '').strip().lower()
    password = data.get('password', '').strip()
    
    if not email or not password:
        return jsonify({'success': False, 'message': 'Please enter both email and password.'}), 400
    
    # Find user by email
    user = users_collection.find_one({'email': email})
    
    if user and check_password_hash(user['password'], password):
        # Check if user is active
        if not user.get('is_active', True):
            return jsonify({'success': False, 'message': 'Your account has been deactivated. Please contact support.'}), 401
        
        # Update last login time
        users_collection.update_one(
            {'_id': user['_id']},
            {'$set': {'last_login': datetime.utcnow()}}
        )
        
        # Set session
        session['user_id'] = str(user['_id'])
        session['username'] = user['username']
        session['email'] = user['email']
        session['role'] = user['role']
        session['first_name'] = user.get('first_name', '')
        session['last_name'] = user.get('last_name', '')
        session['phone'] = user.get('phone', '')
        session['dob'] = user.get('dob', '')
        
        return jsonify({
            'success': True, 
            'message': f'Welcome back, {user["first_name"] or user["username"]}!',
            'role': user['role'],
            'redirect_url': get_post_login_redirect(user['role'])
        })
    
    return jsonify({'success': False, 'message': 'Invalid email or password.'}), 401

@app.route('/register')
def register_page():
    if 'user_id' in session:
        return redirect(get_post_login_redirect(session.get('role')))
    return render_template('register.html')

@app.route('/api/register', methods=['POST'])
def api_register():
    """Registration API endpoint - handles 3-step registration data"""
    data = request.get_json(silent=True) or {}
    
    # Step 1: Role
    role = data.get('role', 'Customer')
    if role not in ['Customer', 'Admin']:
        role = 'Customer'
    
    # Step 2: Personal Information
    first_name = data.get('first_name', '').strip()
    last_name = data.get('last_name', '').strip()
    email = data.get('email', '').strip().lower()
    phone = data.get('phone', '').strip()
    dob = data.get('dob', '').strip()
    
    # Step 3: Security
    username = data.get('username', '').strip().lower()
    password = data.get('password', '').strip()
    confirm_password = data.get('confirm_password', '').strip()
    
    # Validation
    errors = []
    
    if not first_name:
        errors.append('First name is required.')
    if not last_name:
        errors.append('Last name is required.')
    if not email:
        errors.append('Email address is required.')
    elif not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email):
        errors.append('Please enter a valid email address.')
    if not phone:
        errors.append('Phone number is required.')
    elif not re.match(r'^[\+]?[0-9\s\-\(\)]{8,20}$', phone):
        errors.append('Please enter a valid phone number.')
    if not dob:
        errors.append('Date of birth is required.')
    if not username:
        errors.append('Username is required.')
    elif len(username) < 3:
        errors.append('Username must be at least 3 characters long.')
    elif not re.match(r'^[a-zA-Z0-9_]+$', username):
        errors.append('Username can only contain letters, numbers, and underscores.')
    if not password:
        errors.append('Password is required.')
    elif len(password) < 4:
        errors.append('Password must be at least 4 characters.')
    if password != confirm_password:
        errors.append('Passwords do not match.')
    
    # Check for existing email or username
    if users_collection.find_one({'email': email}):
        errors.append('Email address already registered.')
    
    if users_collection.find_one({'username': username}):
        errors.append('Username already taken.')
    
    if errors:
        return jsonify({'success': False, 'message': errors[0], 'errors': errors}), 400
    
    # Hash the password
    hashed_password = generate_password_hash(password)
    
    # Create new user
    new_user = {
        'username': username,
        'email': email,
        'password': hashed_password,
        'role': role,
        'first_name': first_name,
        'last_name': last_name,
        'phone': phone,
        'dob': dob,
        'created_at': datetime.utcnow(),
        'last_login': None,
        'is_active': True,
        'preferences': {
            'newsletter': False,
            'marketing_emails': False
        },
        'addresses': []
    }
    
    try:
        result = users_collection.insert_one(new_user)
        
        return jsonify({
            'success': True,
            'message': f'Welcome to NOVE, {first_name}! Your account has been created.',
            'role': role,
            'redirect_url': url_for('login_page')
        })
    except Exception as e:
        return jsonify({'success': False, 'message': 'An error occurred during registration. Please try again.'}), 500

@app.route('/api/logout', methods=['POST'])
def api_logout():
    """Logout endpoint"""
    session.clear()
    return jsonify({'success': True, 'message': 'Logged out successfully.'})

@app.route('/api/check-auth', methods=['GET'])
def check_auth():
    """Check if user is logged in"""
    if 'user_id' in session:
        return jsonify({
            'authenticated': True,
            'user': get_current_user()
        })
    return jsonify({'authenticated': False})

@app.route('/customer/dashboard')
@app.route('/customer_dashboard')
@login_required
def customer_dashboard():
    return render_template('customer_dashboard.html', user=get_current_user())

@app.route('/browse-bags')
@app.route('/browser_bags')
@login_required
def browse_bags():
    if template_exists('browser_bags.html'):
        return render_template('browser_bags.html', user=get_current_user())
    return redirect(url_for('customer_dashboard'))

@app.route('/search')
@login_required
def search():
    query = request.args.get('q', '').strip().lower()
    results = []
    
    if query:
        # Search in PRODUCT_CATALOG
        for p_id, product in PRODUCT_CATALOG.items():
            if (query in product['name'].lower() or 
                query in product['category'].lower() or 
                query in product['brand'].lower()):
                # Create a copy with the id included for the template
                item = dict(product)
                item['id'] = p_id
                results.append(item)
    
    return render_template('search.html', user=get_current_user(), results=results, query=query)

@app.route('/cart')
@login_required
def cart():
    if template_exists('cart.html'):
        cart_items = get_cart_items()
        totals = get_cart_totals(cart_items)
        return render_template('cart.html', user=get_current_user(), cart=cart_items, totals=totals)
    return redirect(url_for('customer_dashboard'))

@app.route('/checkout')
@login_required
def checkout():
    if template_exists('checkout.html'):
        cart_items = get_cart_items()
        return render_template(
            'checkout.html',
            user=get_current_user(),
            cart=cart_items,
            totals=get_cart_totals(cart_items)
        )
    return redirect(url_for('customer_dashboard'))

@app.route('/my-orders')
@app.route('/my_orders')
@login_required
def my_orders():
    if template_exists('my_orders.html'):
        return render_template('my_orders.html', user=get_current_user(), orders=get_orders(session.get('email')))
    return redirect(url_for('customer_dashboard'))

@app.route('/wishlist')
@login_required
def wishlist():
    if template_exists('wishlist.html'):
        wishlist_items = get_wishlist_items()
        return render_template('wishlist.html', user=get_current_user(), wishlist=wishlist_items)
    return redirect(url_for('customer_dashboard'))

@app.route('/product-details')
@app.route('/product-details/<int:product_id>')
@login_required
def product_details(product_id=None):
    story_key = request.args.get('story', '').strip().lower()
    if not story_key and product_id is not None:
        product_id_map = {
            1: 'ember',
            2: 'aqua',
            3: 'aero',
            4: 'terra'
        }
        story_key = product_id_map.get(product_id, 'ember')
    if story_key not in PRODUCT_STORIES:
        story_key = 'ember'
    if template_exists('product_details.html'):
        return render_template(
            'product_details.html',
            user=get_current_user(),
            product_id=product_id,
            selected_story=story_key,
            current_story=PRODUCT_STORIES[story_key],
            product_stories=PRODUCT_STORIES
        )
    return redirect(url_for('customer_dashboard'))

@app.route('/profile')
@login_required
def profile():
    user = get_current_user()
    if user.get('role') == 'Admin':
        return redirect(url_for('admin_profile'))
    if template_exists('profile.html'):
        return render_template('profile.html', user=user)
    return redirect(url_for('customer_dashboard'))

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.', 'success')
    return redirect(url_for('login_page'))


@app.route('/api/cart/add', methods=['POST'])
@login_required
def api_cart_add():
    data = request.get_json(silent=True) or {}
    product_id = (data.get('product_id') or '').strip()
    if product_id not in PRODUCT_CATALOG:
        return jsonify({'success': False, 'message': 'Product not found.'}), 404

    cart_items = get_cart_items()
    for item in cart_items:
        if item['id'] == product_id:
            item['quantity'] += 1
            save_cart_items(cart_items)
            return jsonify({
                'success': True,
                'message': f"{item['name']} added to cart.",
                'cart_count': sum(product['quantity'] for product in cart_items)
            })

    new_item = dict(PRODUCT_CATALOG[product_id])
    new_item['quantity'] = 1
    cart_items.append(new_item)
    save_cart_items(cart_items)
    return jsonify({
        'success': True,
        'message': f"{new_item['name']} added to cart.",
        'cart_count': sum(product['quantity'] for product in cart_items)
    })


@app.route('/api/cart/update', methods=['POST'])
@login_required
def api_cart_update():
    data = request.get_json(silent=True) or {}
    product_id = (data.get('product_id') or '').strip()
    try:
        quantity = max(1, int(data.get('quantity', 1)))
    except (TypeError, ValueError):
        quantity = 1

    cart_items = get_cart_items()
    for item in cart_items:
        if item['id'] == product_id:
            item['quantity'] = quantity
            save_cart_items(cart_items)
            return jsonify({
                'success': True,
                'message': 'Cart updated.',
                'totals': get_cart_totals(cart_items)
            })

    return jsonify({'success': False, 'message': 'Item not found in cart.'}), 404


@app.route('/api/cart/remove', methods=['POST'])
@login_required
def api_cart_remove():
    data = request.get_json(silent=True) or {}
    product_id = (data.get('product_id') or '').strip()

    cart_items = [item for item in get_cart_items() if item['id'] != product_id]
    save_cart_items(cart_items)
    return jsonify({
        'success': True,
        'message': 'Item removed from cart.',
        'totals': get_cart_totals(cart_items)
    })


@app.route('/api/checkout', methods=['POST'])
@login_required
def api_checkout():
    data = request.get_json(silent=True) or {}
    cart_items = get_cart_items()
    if not cart_items:
        return jsonify({'success': False, 'message': 'Your cart is empty.'}), 400

    first_name = (data.get('first_name') or '').strip()
    last_name = (data.get('last_name') or '').strip()
    email = (data.get('email') or '').strip().lower()
    phone = (data.get('phone') or '').strip()
    address = (data.get('address') or '').strip()
    city = (data.get('city') or '').strip()
    state = (data.get('state') or '').strip()
    pincode = (data.get('pincode') or '').strip()
    payment_method = (data.get('payment_method') or '').strip().lower()

    if not all([first_name, last_name, email, phone, address, city, state, pincode]):
        return jsonify({'success': False, 'message': 'Please complete all personal information fields.'}), 400

    if payment_method not in ['cod', 'card', 'upi']:
        return jsonify({'success': False, 'message': 'Please select a payment method.'}), 400

    payment_details = {}
    if payment_method == 'card':
        card_number = re.sub(r'\s+', '', (data.get('card_number') or '').strip())
        card_name = (data.get('card_name') or '').strip()
        expiry_date = (data.get('expiry_date') or '').strip()
        cvv = (data.get('cvv') or '').strip()
        if not all([card_number, card_name, expiry_date, cvv]):
            return jsonify({'success': False, 'message': 'Please complete all credit card details.'}), 400
        payment_details = {
            'display': f"Card ending {card_number[-4:]}",
            'card_name': card_name
        }
    elif payment_method == 'upi':
        upi_value = (data.get('upi_value') or '').strip()
        if not upi_value:
            return jsonify({'success': False, 'message': 'Please enter your UPI ID or phone number.'}), 400
        payment_details = {
            'display': upi_value
        }
    else:
        payment_details = {
            'display': 'Cash on Delivery'
        }

    customer_info = {
        'first_name': first_name,
        'last_name': last_name,
        'email': email,
        'phone': phone,
        'address': address,
        'city': city,
        'state': state,
        'pincode': pincode
    }

    totals = get_cart_totals(cart_items)
    order_record = create_order_record(customer_info, payment_method, payment_details, cart_items, totals)
    save_order(order_record)

    session['phone'] = phone
    session['cart'] = []
    session.modified = True

    return jsonify({
        'success': True,
        'message': 'Checkout successful.',
        'redirect_url': url_for('my_orders')
    })


@app.route('/api/wishlist/add', methods=['POST'])
@login_required
def api_wishlist_add():
    data = request.get_json(silent=True) or {}
    product_id = (data.get('product_id') or '').strip()
    if product_id not in PRODUCT_CATALOG:
        return jsonify({'success': False, 'message': 'Product not found.'}), 404

    wishlist = session.get('wishlist', [])
    if product_id in wishlist:
        return jsonify({'success': True, 'message': 'Already in wishlist.'})

    wishlist.append(product_id)
    session['wishlist'] = wishlist
    session.modified = True
    return jsonify({
        'success': True,
        'message': f"{PRODUCT_CATALOG[product_id]['name']} added to wishlist."
    })


@app.route('/api/wishlist/remove', methods=['POST'])
@login_required
def api_wishlist_remove():
    data = request.get_json(silent=True) or {}
    product_id = (data.get('product_id') or '').strip()

    wishlist = session.get('wishlist', [])
    if product_id in wishlist:
        wishlist.remove(product_id)
        session['wishlist'] = wishlist
        session.modified = True
        return jsonify({'success': True, 'message': 'Removed from wishlist.'})

    return jsonify({'success': False, 'message': 'Item not in wishlist.'}), 404


@app.route('/api/profile/update', methods=['POST'])
@login_required
def api_profile_update():
    data = request.get_json(silent=True) or {}
    first_name = data.get('first_name', '').strip()
    last_name = data.get('last_name', '').strip()
    phone = data.get('phone', '').strip()
    dob = data.get('dob', '').strip()
    
    if not first_name or not last_name:
        return jsonify({'success': False, 'message': 'First and last name are required.'}), 400
        
    user_id = session.get('user_id')
    from bson.objectid import ObjectId
    
    try:
        users_collection.update_one(
            {'_id': ObjectId(user_id)},
            {'$set': {
                'first_name': first_name,
                'last_name': last_name,
                'phone': phone,
                'dob': dob
            }}
        )
        
        # Update session
        session['first_name'] = first_name
        session['last_name'] = last_name
        session['phone'] = phone
        session['dob'] = dob
        
        return jsonify({'success': True, 'message': 'Profile updated successfully.'})
    except Exception as e:
        return jsonify({'success': False, 'message': 'Error updating profile.'}), 500

@app.route('/api/profile/change-password', methods=['POST'])
@login_required
def api_change_password():
    data = request.get_json(silent=True) or {}
    current_password = data.get('current_password', '').strip()
    new_password = data.get('new_password', '').strip()
    confirm_password = data.get('confirm_password', '').strip()
    
    if not current_password or not new_password:
        return jsonify({'success': False, 'message': 'All fields are required.'}), 400
        
    if new_password != confirm_password:
        return jsonify({'success': False, 'message': 'New passwords do not match.'}), 400
        
    if len(new_password) < 4:
        return jsonify({'success': False, 'message': 'New password must be at least 4 characters.'}), 400
        
    user_id = session.get('user_id')
    from bson.objectid import ObjectId
    user = users_collection.find_one({'_id': ObjectId(user_id)})
    
    if not user or not check_password_hash(user['password'], current_password):
        return jsonify({'success': False, 'message': 'Incorrect current password.'}), 401
        
    try:
        hashed_password = generate_password_hash(new_password)
        users_collection.update_one(
            {'_id': ObjectId(user_id)},
            {'$set': {'password': hashed_password}}
        )
        return jsonify({'success': True, 'message': 'Password changed successfully.'})
    except Exception as e:
        return jsonify({'success': False, 'message': 'Error updating password.'}), 500

@app.route('/api/profile/delete-account', methods=['POST'])
@login_required
def api_delete_account():
    user_id = session.get('user_id')
    from bson.objectid import ObjectId
    
    try:
        users_collection.delete_one({'_id': ObjectId(user_id)})
        session.clear()
        return jsonify({'success': True, 'message': 'Account deleted successfully.', 'redirect_url': url_for('login_page')})
    except Exception as e:
        return jsonify({'success': False, 'message': 'Error deleting account.'}), 500

@app.route('/admin/manage-categories')
@admin_required
def admin_manage_categories():
    # Calculate product count per category from PRODUCT_CATALOG
    cat_counts = {}
    for p in PRODUCT_CATALOG.values():
        cat = p.get('category', 'Uncategorized')
        cat_counts[cat] = cat_counts.get(cat, 0) + 1
    
    categories = []
    for cat_name, count in cat_counts.items():
        categories.append({
            'id': cat_name.lower().replace(' ', '-'),
            'name': cat_name,
            'product_count': count,
            'description': PRODUCT_STORIES.get(cat_name.lower(), {}).get('intro', f'Explore our {cat_name} collection.')
        })
    
    current_user = get_current_user()
    return render_template('manage_categories.html', categories=categories, current_user=current_user)


@app.route('/admin/manage-products')
@admin_required
def admin_manage_products():
    current_user = get_current_user()
    return render_template('manage_products.html', catalog=PRODUCT_CATALOG, current_user=current_user)


@app.route('/admin/manage-orders')
@admin_required
def admin_manage_orders():
    current_user = get_current_user()
    orders = get_orders()
    return render_template('manage_order.html', orders=orders, current_user=current_user)


@app.route('/admin/manage-customers')
@admin_required
def admin_manage_customers():
    users = list(users_collection.find({}, {'password': 0}))
    for user in users:
        user['_id'] = str(user['_id'])
    current_user = get_current_user()
    return render_template('manage_customer.html', users=users, current_user=current_user)


@app.route('/admin/inventory')
@admin_required
def admin_inventory():
    current_user = get_current_user()
    # Mock data for inventory
    inventory = []
    for product_id, details in PRODUCT_CATALOG.items():
        inventory.append({
            'id': product_id,
            'name': details['name'],
            'category': details['category'],
            'stock': 15, # Mock stock level
            'status': 'In Stock'
        })
    return render_template('manage_inventory.html', inventory=inventory, current_user=current_user)


@app.route('/admin/payments')
@admin_required
def admin_payments():
    current_user = get_current_user()
    orders = get_orders()
    return render_template('manage_payment.html', orders=orders, current_user=current_user)


@app.route('/admin/offers')
@admin_required
def admin_offers():
    current_user = get_current_user()
    return render_template('manage_offer_discount.html', current_user=current_user)


@app.route('/admin/reports')
@admin_required
def admin_reports():
    current_user = get_current_user()
    orders = get_orders()
    total_users = users_collection.count_documents({})
    total_orders = len(orders)
    total_revenue = sum(order.get('totals', {}).get('total', 0) for order in orders)
    
    # Category stats
    cat_sales = {}
    for order in orders:
        for item in order.get('items', []):
            cat = item.get('category', 'Classic')
            cat_sales[cat] = cat_sales.get(cat, 0) + 1
            
    return render_template('manage_report.html', 
                         orders=orders, 
                         total_users=total_users,
                         total_orders=total_orders,
                         total_revenue=total_revenue,
                         cat_sales=cat_sales,
                         current_user=current_user)


@app.route('/admin/profile')
@admin_required
def admin_profile():
    current_user = get_current_user()
    return render_template('admin_profile.html', user=current_user, current_user=current_user)


@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    users = list(users_collection.find({}, {'password': 0}))
    for user in users:
        user['_id'] = str(user['_id'])
    
    # Calculate stats
    total_users = users_collection.count_documents({})
    all_orders = get_orders()
    total_orders = len(all_orders)
    
    # For revenue, we sum the 'total' from each order's 'totals' dictionary
    total_revenue = sum(order.get('totals', {}).get('total', 0) for order in all_orders)
    
    # If session orders are empty, use user's requested numbers as fallback for demo
    if total_revenue == 0 and total_orders == 0:
        total_users = max(total_users, 2)
        total_orders = 1
        total_revenue = 27042

    current_user = get_current_user()

    # Calculate product count per category for inventory overview
    cat_counts = {}
    for p in PRODUCT_CATALOG.values():
        cat = p.get('category', 'Uncategorized')
        cat_counts[cat] = cat_counts.get(cat, 0) + 1

    return render_template(
        'admin_dashboard.html', 
        users=users, 
        current_user=current_user,
        orders=all_orders,
        cat_counts=cat_counts,
        stats={
            'total_users': total_users,
            'total_orders': total_orders,
            'total_revenue': total_revenue
        }
    )

# Error handlers
@app.errorhandler(404)
def not_found(error):
    if template_exists('404.html'):
        return render_template('404.html'), 404
    return 'Page not found', 404

@app.errorhandler(500)
def internal_error(error):
    if template_exists('500.html'):
        return render_template('500.html'), 500
    return 'Internal server error', 500

# Run the app
if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
