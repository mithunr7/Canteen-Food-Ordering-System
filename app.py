from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import mysql.connector
from mysql.connector import Error
from flask import abort

def admin_only():
    if 'srn' not in session or session.get('role') != 'Admin':
        abort(403)

app = Flask(__name__)
app.secret_key = "canteen_secret_key"

# Database connection
def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="mithun123",   # change this if needed
        database="dbms_minip"
    )

@app.route('/')
def index():
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        srn = request.form['srn']
        name = request.form['name']
        password = request.form['password']
        role = request.form['role']

        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("INSERT INTO Users (SRN, Name, PasswordHash, Role, Balance) VALUES (%s, %s, %s, %s, %s)",
                           (srn, name, password, role, 500.00))
            conn.commit()
            flash("Registration successful! Please login.", "success")
            return redirect(url_for('index'))
        except Error as e:
            flash(f"Error: {str(e)}", "danger")
        finally:
            cursor.close()
            conn.close()

    return render_template('register.html')

@app.route('/login', methods=['POST'])
def login():
    srn = request.form['srn']
    password = request.form['password']

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM Users WHERE SRN = %s AND PasswordHash = %s", (srn, password))
    user = cursor.fetchone()

    if user:
        session['srn'] = user['SRN']
        session['user_name'] = user['Name']
        session['role'] = user['Role']
        flash("Login successful!", "success")
        return redirect(url_for('menu'))
    else:
        flash("Invalid SRN or password.", "danger")
        return redirect(url_for('index'))

@app.route('/logout')
def logout():
    session.clear()
    flash("Logged out successfully.", "info")
    return redirect(url_for('index'))

@app.route('/admin')
def admin_dashboard():
    # admin-only page showing orders, menu items, feedback, user list
    if 'srn' not in session or session.get('role') != 'Admin':
        flash("Admin access required.", "danger")
        return redirect(url_for('menu'))
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    # All orders
    cur.execute("""
        SELECT o.OrderID, o.SRN, o.OrderDateTime, o.Status, o.TokenNo, v.VenueName, p.PaymentStatus, p.Amount
        FROM Orders o
        LEFT JOIN Venue v ON o.VenueID = v.VenueID
        LEFT JOIN Payment p ON o.OrderID = p.OrderID
        ORDER BY o.OrderDateTime DESC
    """)
    all_orders = cur.fetchall()

    # Menu items
    cur.execute("SELECT ItemID, ItemName, Price, Availability FROM MenuItem ORDER BY ItemName")
    menu_items = cur.fetchall()

    # Feedback
    cur.execute("""
        SELECT f.FeedbackID, f.SRN, f.VenueID, f.Rating, f.Comments, f.OrderID, v.VenueName
        FROM Feedback f
        LEFT JOIN Venue v ON f.VenueID = v.VenueID
        ORDER BY f.FeedbackID DESC
    """)
    feedbacks = cur.fetchall()

    # Users (for balance updates)
    cur.execute("SELECT SRN, Name, Role, Balance FROM Users ORDER BY Name")
    users = cur.fetchall()

    cur.close()
    conn.close()

    return render_template('admin.html', orders=all_orders, menu_items=menu_items, feedbacks=feedbacks, users=users)

@app.route('/admin/update_order_status', methods=['POST'])
def admin_update_order_status():
    admin_only()
    order_id = request.form.get('order_id')
    new_status = request.form.get('status')
    if not order_id or not new_status:
        flash("Missing data", "danger")
        return redirect(url_for('admin_dashboard'))
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("UPDATE Orders SET Status = %s WHERE OrderID = %s", (new_status, order_id))
        conn.commit()
    except Exception as e:
        flash(f"Error updating order: {e}", "danger")
    finally:
        cur.close(); conn.close()
    flash("Order status updated.", "success")
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/update_menu_item', methods=['POST'])
def admin_update_menu_item():
    admin_only()
    item_id = request.form.get('item_id')
    price = request.form.get('price')
    availability = request.form.get('availability')
    if not item_id:
        flash("Missing item id", "danger")
        return redirect(url_for('admin_dashboard'))
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        # make sure price is numeric; if provided update it
        if price:
            cur.execute("UPDATE MenuItem SET Price = %s WHERE ItemID = %s", (float(price), item_id))
        if availability is not None:
            avail_val = 1 if availability == '1' else 0
            cur.execute("UPDATE MenuItem SET Availability = %s WHERE ItemID = %s", (avail_val, item_id))
        conn.commit()
    except Exception as e:
        flash(f"Error updating menu item: {e}", "danger")
    finally:
        cur.close(); conn.close()
    flash("Menu item updated.", "success")
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/add_balance', methods=['POST'])
def admin_add_balance():
    admin_only()
    target_srn = request.form.get('target_srn')
    amount = request.form.get('amount')
    if not target_srn or not amount:
        flash("Missing fields", "danger")
        return redirect(url_for('admin_dashboard'))
    try:
        amt = float(amount)
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("UPDATE Users SET Balance = Balance + %s WHERE SRN = %s", (amt, target_srn))
        conn.commit()
    except Exception as e:
        flash(f"Error adding balance: {e}", "danger")
    finally:
        cur.close(); conn.close()
    flash("Balance updated.", "success")
    return redirect(url_for('admin_dashboard'))


@app.route('/menu')
def menu():
    if 'srn' not in session:
        flash("Please login first.", "warning")
        return redirect(url_for('index'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT mi.ItemID, mi.ItemName, mi.Price, mi.Availability, v.VenueName
        FROM MenuItem mi
        JOIN Venue v ON mi.VenueID = v.VenueID
    """)
    menu_items = cursor.fetchall()

    cursor.execute("SELECT Balance FROM Users WHERE SRN = %s", (session['srn'],))
    balance = cursor.fetchone()['Balance']

    cursor.close()
    conn.close()

    return render_template('menu.html', menu_items=menu_items, balance=balance)

@app.route('/place_order', methods=['POST'])
def place_order():
    if 'srn' not in session:
        return jsonify({'success': False, 'message': 'Please login first'})

    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'message': 'Invalid data received'})

    item_id = int(data.get('item_id'))
    qty = int(data.get('quantity'))
    venue_id = int(data.get('venue_id', 1))
    payment_mode = data.get('payment_mode', 'UPI')

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Call your existing stored procedure (it triggers balance update)
        cursor.callproc('PlaceCompleteOrder', [session['srn'], venue_id, payment_mode, item_id, qty])

        order_info = None
        for result in cursor.stored_results():
            order_info = result.fetchone()

        conn.commit()

        # ✅ Fetch updated balance directly from DB (to reflect trigger changes)
        cursor.execute("SELECT Balance FROM Users WHERE SRN = %s", (session['srn'],))
        balance_result = cursor.fetchone()
        new_balance = float(balance_result['Balance']) if balance_result else None

        cursor.close()
        conn.close()

        if order_info:
            return jsonify({
                'success': True,
                'message': order_info.get('Message', 'Order placed successfully!'),
                'balance': new_balance
            })
        else:
            return jsonify({
                'success': True,
                'message': 'Order placed successfully!',
                'balance': new_balance
            })

    except mysql.connector.Error as err:
        print("MYSQL ERROR:", err)
        return jsonify({'success': False, 'message': f'MySQL Error: {err}'})
    except Exception as e:
        print("ERROR:", e)
        return jsonify({'success': False, 'message': f'Error: {e}'})

@app.route('/orders')
def orders():
    if 'srn' not in session:
        flash("Please login first.", "warning")
        return redirect(url_for('index'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT o.OrderID, v.VenueName, o.OrderDateTime, o.Status, o.TokenNo, p.Amount
        FROM Orders o
        JOIN Venue v ON o.VenueID = v.VenueID
        JOIN Payment p ON o.OrderID = p.OrderID
        WHERE o.SRN = %s
        ORDER BY o.OrderDateTime DESC
    """, (session['srn'],))
    orders = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template('orders.html', orders=orders)

@app.route('/feedback', methods=['GET', 'POST'])
def feedback():
    if 'srn' not in session:
        flash("Please login first.", "warning")
        return redirect(url_for('index'))

    if request.method == 'POST':
        venue_id = request.form['venue_id']
        rating = request.form['rating']
        comments = request.form['comments']

        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO Feedback (SRN, VenueID, Rating, Comments) VALUES (%s, %s, %s, %s)",
                (session['srn'], venue_id, rating, comments)
            )
            conn.commit()
            flash("Feedback submitted successfully!", "success")
        except Error as e:
            flash(f"Error submitting feedback: {str(e)}", "danger")
        finally:
            cursor.close()
            conn.close()

    return render_template('feedback.html')

@app.route('/check_balance', methods=['GET'])
def check_balance():
    if 'srn' not in session:
        return jsonify({'error': 'User not logged in'}), 401

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT Balance FROM Users WHERE SRN = %s", (session['srn'],))
        result = cursor.fetchone()
        cursor.close()
        conn.close()

        if result and 'Balance' in result:
            return jsonify({'balance': float(result['Balance'])})
        else:
            return jsonify({'error': 'Balance not found for user'}), 404

    except mysql.connector.Error as db_err:
        print("MySQL Error:", db_err)
        return jsonify({'error': f"MySQL Error: {db_err}"}), 500
    except Exception as e:
        print("Error:", e)
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True)
