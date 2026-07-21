from flask import Flask, request, jsonify, render_template_string, session
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import json
import os

app = Flask(__name__)
app.secret_key = "change_this_secret_key"
DATA_FILE = "payroll.json"

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "users": [
            {
                "username": "admin",
                "password": generate_password_hash("admin123"),
                "role": "admin"
            }
        ],
        "employees": [],
        "payments": []
    }

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

data = load_data()

HTML_PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Employee Payroll Management System</title>
<style>
*{box-sizing:border-box;font-family:Arial,sans-serif}
body{margin:0;background:linear-gradient(135deg,#0f172a,#1e293b);color:#fff;min-height:100vh}
.container{width:95%;max-width:1200px;margin:auto;padding:20px}
.header{text-align:center;padding:20px;background:rgba(255,255,255,.08);border-radius:16px;margin-bottom:20px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:20px}
.card{background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.12);border-radius:16px;padding:20px;box-shadow:0 10px 30px rgba(0,0,0,.2)}
h2{margin-top:0}
input,button{width:100%;padding:12px;margin:8px 0 14px 0;border:none;border-radius:10px;outline:none}
input{background:#f8fafc;color:#111}
button{background:#22c55e;color:#fff;font-weight:bold;cursor:pointer}
button:hover{background:#16a34a}
.info{background:#3b82f6}
.info:hover{background:#2563eb}
.danger{background:#ef4444}
.danger:hover{background:#dc2626}
.result{background:#0b1220;padding:15px;border-radius:12px;margin-top:10px;white-space:pre-wrap}
table{width:100%;border-collapse:collapse;margin-top:10px;background:rgba(255,255,255,.06);border-radius:12px;overflow:hidden}
th,td{padding:10px;border-bottom:1px solid rgba(255,255,255,.1);text-align:left;font-size:14px}
th{background:rgba(255,255,255,.12)}
.row{display:flex;gap:10px;flex-wrap:wrap}
.row button{flex:1;min-width:180px}
.small{font-size:13px;opacity:.9}
</style>
</head>
<body>
<div class="container">
<div class="header">
<h1>Employee Payroll Management System</h1>
<p>Login, add employee, delete employee, salary pay, printable payslip, and monthly report</p>
</div>

<div class="grid">
<div class="card">
<h2>Login</h2>
<input id="login_username" placeholder="Username">
<input id="login_password" type="password" placeholder="Password">
<button onclick="login()">Login</button>
<button class="danger" onclick="logout()">Logout</button>
<div id="login_result" class="result"></div>
</div>

<div class="card">
<h2>Add Employee</h2>
<input id="emp_name" placeholder="Employee Name">
<input id="emp_id" placeholder="Employee ID">
<input id="position" placeholder="Job Position">
<input id="basic_salary" type="number" placeholder="Basic Salary">
<input id="allowance" type="number" placeholder="Allowance" value="0">
<input id="bonus" type="number" placeholder="Bonus" value="0">
<input id="deduction" type="number" placeholder="Deduction" value="0">
<input id="emp_username" placeholder="Employee Username">
<input id="emp_password" type="password" placeholder="Employee Password">
<button onclick="addEmployee()">Save Employee</button>
<div id="emp_result" class="result"></div>
</div>

<div class="card">
<h2>Pay Salary</h2>
<input id="pay_emp_id" placeholder="Employee ID">
<input id="overtime" type="number" placeholder="Overtime" value="0">
<input id="late_deduction" type="number" placeholder="Late Deduction" value="0">
<input id="tax" type="number" placeholder="Tax" value="0">
<button onclick="paySalary()">Generate Payslip</button>
<div class="row">
<button class="info" onclick="printPayslip()">Print Payslip</button>
</div>
<div id="pay_result" class="result"></div>
</div>

<div class="card">
<h2>Employee Dashboard</h2>
<input id="dashboard_emp_id" placeholder="Employee ID">
<button class="info" onclick="getEmployee()">Load Profile</button>
<button class="info" onclick="getMyPayslips()">My Payslips</button>
<button class="danger" onclick="deleteEmployee()">Delete Employee</button>
<div id="dashboard_result" class="result"></div>
</div>
</div>

<div class="card" style="margin-top:20px;">
<h2>Monthly Salary Report</h2>
<input id="report_month" placeholder="YYYY-MM">
<button class="info" onclick="monthlyReport()">Generate Report</button>
<div id="report_result" class="result"></div>
</div>

<div class="card" style="margin-top:20px;">
<h2>All Employees</h2>
<button onclick="loadEmployees()">Refresh Employees</button>
<div id="employees_table"></div>
</div>

<div class="card" style="margin-top:20px;">
<h2>Payroll History</h2>
<button onclick="loadHistory()">Load History</button>
<div id="history_result" class="result"></div>
</div>
</div>

<script>
async function api(url, method='GET', body=null) {
    const options = {
        method: method,
        headers: {'Content-Type': 'application/json'}
    };
    if (body !== null) options.body = JSON.stringify(body);
    const res = await fetch(url, options);
    return await res.json();
}

async function login() {
    const data = await api('/login', 'POST', {
        username: document.getElementById('login_username').value,
        password: document.getElementById('login_password').value
    });
    document.getElementById('login_result').innerHTML = `<b>${data.message}</b>${data.role ? '<br>Role: ' + data.role : ''}`;
}

async function logout() {
    const data = await api('/logout', 'POST');
    document.getElementById('login_result').innerHTML = `<b>${data.message}</b>`;
}

async function addEmployee() {
    const data = await api('/add_employee', 'POST', {
        name: document.getElementById('emp_name').value,
        employee_id: document.getElementById('emp_id').value,
        position: document.getElementById('position').value,
        basic_salary: parseFloat(document.getElementById('basic_salary').value || 0),
        allowance: parseFloat(document.getElementById('allowance').value || 0),
        bonus: parseFloat(document.getElementById('bonus').value || 0),
        deduction: parseFloat(document.getElementById('deduction').value || 0),
        username: document.getElementById('emp_username').value,
        password: document.getElementById('emp_password').value
    });
    document.getElementById('emp_result').innerHTML = `<b>${data.message}</b>`;
    loadEmployees();
}

async function paySalary() {
    const data = await api('/pay_salary', 'POST', {
        employee_id: document.getElementById('pay_emp_id').value,
        overtime: parseFloat(document.getElementById('overtime').value || 0),
        late_deduction: parseFloat(document.getElementById('late_deduction').value || 0),
        tax: parseFloat(document.getElementById('tax').value || 0)
    });

    if (data.payslip) {
        const p = data.payslip;
        document.getElementById('pay_result').innerHTML = `
            <b>${data.message}</b><br><br>
            Name: ${p.name}<br>
            Employee ID: ${p.employee_id}<br>
            Position: ${p.position}<br>
            Basic Salary: ${p.basic_salary}<br>
            Allowance: ${p.allowance}<br>
            Bonus: ${p.bonus}<br>
            Overtime: ${p.overtime}<br>
            Gross Salary: ${p.gross_salary}<br>
            Total Deductions: ${p.total_deductions}<br>
            Net Salary: <b>${p.net_salary}</b><br>
            Paid At: ${p.paid_at}
        `;
    } else {
        document.getElementById('pay_result').innerHTML = `<b>${data.message}</b>`;
    }
}

async function printPayslip() {
    const empId = document.getElementById('pay_emp_id').value;
    if (!empId) {
        alert('Please enter Employee ID');
        return;
    }
    window.open('/print_payslip/' + empId, '_blank');
}

async function getEmployee() {
    const empId = document.getElementById('dashboard_emp_id').value;
    const res = await fetch('/employee/' + empId);
    const data = await res.json();
    document.getElementById('dashboard_result').innerHTML = data.message ? `<b>${data.message}</b>` : `
        <b>Employee Profile</b><br>
        Name: ${data.name}<br>
        Employee ID: ${data.employee_id}<br>
        Position: ${data.position}<br>
        Basic Salary: ${data.basic_salary}<br>
        Allowance: ${data.allowance}<br>
        Bonus: ${data.bonus}<br>
        Deduction: ${data.deduction}<br>
        Username: ${data.username || ''}
    `;
}

async function getMyPayslips() {
    const empId = document.getElementById('dashboard_emp_id').value;
    const res = await fetch('/employee_payslips/' + empId);
    const data = await res.json();

    if (!data.length) {
        document.getElementById('dashboard_result').innerHTML = '<b>No payslips found.</b>';
        return;
    }

    let html = '<b>My Payslips</b><br><br>';
    data.forEach(p => {
        html += `
            <div style="padding:10px;border:1px solid #444;border-radius:8px;margin-bottom:10px;">
                Month: ${p.month}<br>
                Gross Salary: ${p.gross_salary}<br>
                Deductions: ${p.total_deductions}<br>
                Net Salary: <b>${p.net_salary}</b><br>
                Paid At: ${p.paid_at}
            </div>
        `;
    });
    document.getElementById('dashboard_result').innerHTML = html;
}

async function deleteEmployee() {
    const empId = document.getElementById('dashboard_emp_id').value;
    if (!empId) {
        alert('Please enter Employee ID');
        return;
    }
    const data = await api('/delete_employee/' + empId, 'DELETE');
    document.getElementById('dashboard_result').innerHTML = `<b>${data.message}</b>`;
    loadEmployees();
}

async function monthlyReport() {
    const month = document.getElementById('report_month').value;
    const res = await fetch('/monthly_report/' + month);
    const data = await res.json();

    if (data.message) {
        document.getElementById('report_result').innerHTML = `<b>${data.message}</b>`;
        return;
    }

    document.getElementById('report_result').innerHTML = `
        <b>Monthly Report: ${data.month}</b><br><br>
        Employees Paid: ${data.employees_paid}<br>
        Total Paid: ${data.total_paid}<br>
        Total Bonus: ${data.total_bonus}<br>
        Total Deductions: ${data.total_deductions}
    `;
}

async function loadHistory() {
    const res = await fetch('/history');
    const data = await res.json();

    if (!data.length) {
        document.getElementById('history_result').innerHTML = '<b>No history found.</b>';
        return;
    }

    let html = '<b>Payroll History</b><br><br>';
    data.forEach(p => {
        html += `
            <div style="padding:10px;border:1px solid #444;border-radius:8px;margin-bottom:10px;">
                ${p.name} | ${p.employee_id}<br>
                Month: ${p.month}<br>
                Net Salary: <b>${p.net_salary}</b><br>
                Paid At: ${p.paid_at}
            </div>
        `;
    });
    document.getElementById('history_result').innerHTML = html;
}

async function loadEmployees() {
    const res = await fetch('/employees');
    const data = await res.json();

    if (!data.length) {
        document.getElementById('employees_table').innerHTML = '<p>No employees found.</p>';
        return;
    }

    let html = '<table><tr><th>Name</th><th>ID</th><th>Username</th><th>Position</th><th>Basic</th><th>Bonus</th></tr>';
    data.forEach(emp => {
        html += `<tr>
            <td>${emp.name}</td>
            <td>${emp.employee_id}</td>
            <td>${emp.username || ''}</td>
            <td>${emp.position}</td>
            <td>${emp.basic_salary}</td>
            <td>${emp.bonus}</td>
        </tr>`;
    });
    html += '</table>';
    document.getElementById('employees_table').innerHTML = html;
}

loadEmployees();
</script>
</body>
</html>
"""

@app.route("/")
def home():
    return render_template_string(HTML_PAGE)

@app.route("/login", methods=["POST"])
def login():
    payload = request.get_json()
    username = payload.get("username", "")
    password = payload.get("password", "")

    for user in data["users"]:
        if user["username"] == username and check_password_hash(user["password"], password):
            session["role"] = user["role"]
            session["username"] = username
            return jsonify({"message": "Login successful", "role": user["role"]})

    for emp in data["employees"]:
        if emp.get("username") == username and check_password_hash(emp.get("password_hash", ""), password):
            session["role"] = "employee"
            session["username"] = username
            session["employee_id"] = emp["employee_id"]
            return jsonify({"message": "Employee login successful", "role": "employee"})

    return jsonify({"message": "Invalid credentials"}), 401

@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"message": "Logged out successfully"})

@app.route("/add_employee", methods=["POST"])
def add_employee():
    if session.get("role") != "admin":
        return jsonify({"message": "Admin only"}), 403

    payload = request.get_json()

    if len(data["employees"]) >= 50:
        return jsonify({"message": "Employee limit reached (50)."})

    emp_id = payload.get("employee_id", "")
    if any(e["employee_id"] == emp_id for e in data["employees"]):
        return jsonify({"message": "Employee ID already exists."})

    emp = {
        "name": payload.get("name", ""),
        "employee_id": emp_id,
        "position": payload.get("position", ""),
        "basic_salary": float(payload.get("basic_salary", 0)),
        "allowance": float(payload.get("allowance", 0)),
        "bonus": float(payload.get("bonus", 0)),
        "deduction": float(payload.get("deduction", 0)),
        "username": payload.get("username", ""),
        "password_hash": generate_password_hash(payload.get("password", "")),
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    data["employees"].append(emp)
    save_data(data)
    return jsonify({"message": "Employee added successfully"})

@app.route("/delete_employee/<employee_id>", methods=["DELETE"])
def delete_employee(employee_id):
    if session.get("role") != "admin":
        return jsonify({"message": "Admin only"}), 403

    before_count = len(data["employees"])
    data["employees"] = [e for e in data["employees"] if e["employee_id"] != employee_id]

    if len(data["employees"]) == before_count:
        return jsonify({"message": "Employee not found"}), 404

    data["payments"] = [p for p in data["payments"] if p["employee_id"] != employee_id]
    save_data(data)
    return jsonify({"message": "Employee deleted successfully"})

@app.route("/employees")
def employees():
    return jsonify(data["employees"])

@app.route("/employee/<employee_id>")
def employee_detail(employee_id):
    for emp in data["employees"]:
        if emp["employee_id"] == employee_id:
            return jsonify(emp)
    return jsonify({"message": "Employee not found."}), 404

@app.route("/pay_salary", methods=["POST"])
def pay_salary():
    if session.get("role") != "admin":
        return jsonify({"message": "Admin only"}), 403

    payload = request.get_json()
    emp_id = payload.get("employee_id", "")

    employee = None
    for emp in data["employees"]:
        if emp["employee_id"] == emp_id:
            employee = emp
            break

    if not employee:
        return jsonify({"message": "Employee not found."}), 404

    overtime = float(payload.get("overtime", 0))
    late_deduction = float(payload.get("late_deduction", 0))
    tax = float(payload.get("tax", 0))

    gross_salary = employee["basic_salary"] + employee["allowance"] + employee["bonus"] + overtime
    total_deductions = employee["deduction"] + late_deduction + tax
    net_salary = gross_salary - total_deductions

    payslip = {
        "employee_id": emp_id,
        "name": employee["name"],
        "position": employee["position"],
        "basic_salary": employee["basic_salary"],
        "allowance": employee["allowance"],
        "bonus": employee["bonus"],
        "overtime": overtime,
        "gross_salary": round(gross_salary, 2),
        "deduction": employee["deduction"],
        "late_deduction": late_deduction,
        "tax": tax,
        "total_deductions": round(total_deductions, 2),
        "net_salary": round(net_salary, 2),
        "paid_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "month": datetime.now().strftime("%Y-%m")
    }

    data["payments"].append(payslip)
    save_data(data)
    return jsonify({"message": "Salary paid successfully", "payslip": payslip})

@app.route("/print_payslip/<employee_id>")
def print_payslip(employee_id):
    slips = [p for p in data["payments"] if p["employee_id"] == employee_id]
    if not slips:
        return "No payslip found", 404

    slip = slips[-1]
    html = f"""
    <html>
    <head>
        <title>Payslip</title>
        <style>
            body{{font-family:Arial;padding:30px;background:#f8fafc}}
            .box{{border:1px solid #000;padding:20px;max-width:700px;margin:auto;background:#fff}}
            h2{{text-align:center}}
            table{{width:100%;border-collapse:collapse}}
            td{{padding:10px;border-bottom:1px solid #ddd}}
        </style>
    </head>
    <body>
        <div class="box">
            <h2>Payslip</h2>
            <table>
                <tr><td>Name</td><td>{slip['name']}</td></tr>
                <tr><td>Employee ID</td><td>{slip['employee_id']}</td></tr>
                <tr><td>Position</td><td>{slip['position']}</td></tr>
                <tr><td>Basic Salary</td><td>{slip['basic_salary']}</td></tr>
                <tr><td>Allowance</td><td>{slip['allowance']}</td></tr>
                <tr><td>Bonus</td><td>{slip['bonus']}</td></tr>
                <tr><td>Overtime</td><td>{slip['overtime']}</td></tr>
                <tr><td>Gross Salary</td><td>{slip['gross_salary']}</td></tr>
                <tr><td>Total Deductions</td><td>{slip['total_deductions']}</td></tr>
                <tr><td>Net Salary</td><td>{slip['net_salary']}</td></tr>
                <tr><td>Paid At</td><td>{slip['paid_at']}</td></tr>
            </table>
        </div>
        <script>window.print();</script>
    </body>
    </html>
    """
    return html

@app.route("/employee_payslips/<employee_id>")
def employee_payslips(employee_id):
    slips = [p for p in data["payments"] if p["employee_id"] == employee_id]
    return jsonify(slips)

@app.route("/history")
def history():
    return jsonify(data["payments"])

@app.route("/monthly_report/<month>")
def monthly_report(month):
    slips = [p for p in data["payments"] if p.get("month") == month]
    total_paid = round(sum(p["net_salary"] for p in slips), 2)
    total_bonus = round(sum(p["bonus"] for p in slips), 2)
    total_deductions = round(sum(p["total_deductions"] for p in slips), 2)

    return jsonify({
        "month": month,
        "employees_paid": len(slips),
        "total_paid": total_paid,
        "total_bonus": total_bonus,
        "total_deductions": total_deductions,
        "details": slips
    })

if __name__ == "__main__":
    app.run(debug=True)