from datetime import date, timedelta
from models import Admin, Book, Category, Issue, Notification, ReturnRecord, Settings, Student, db


def seed_database() -> None:
    """Populate initial demo data once without duplicating records on restart."""
    settings = Settings.query.first()
    if not settings:
        settings = Settings(
            library_name="SmartLib Central Library",
            college_name="Department of Master of Computer Applications (MCA)",
            fine_per_day=5.0,
            default_loan_days=14,
            low_stock_threshold=2,
            max_books_per_student=5,
        )
        db.session.add(settings)
        db.session.flush()

    admin = Admin.query.filter_by(username="admin").first()
    if Admin.query.count() == 0:
        admin = Admin(
            username="admin",
            full_name="Dr. Rajesh Kulkarni",
            email="admin@smartlibrary.edu",
            role="Chief Librarian",
            must_change_password=True,
        )
        admin.set_password("Admin@123")
        db.session.add(admin)
        db.session.flush()
    elif not admin:
        admin = Admin.query.first()

    # Do not re-seed sample entities if categories/books/students already exist
    if Category.query.count() > 0 or Book.query.count() > 0 or Student.query.count() > 0:
        db.session.commit()
        return

    categories_data = [
        ("Computer Science", "Algorithms, Operating Systems, Theory of Computation, and Compilers"),
        ("Web & Full Stack", "Python, Flask, JavaScript, REST APIs, and Cloud Architectures"),
        ("Database & AI", "SQL, NoSQL, Machine Learning, Deep Learning, and Data Science"),
        ("Software Engineering", "System Design, Agile Practices, Testing, and Design Patterns"),
        ("Mathematics & Logic", "Discrete Mathematics, Probability, Statistics, and Linear Algebra"),
    ]
    categories = {}
    for name, desc in categories_data:
        cat = Category(name=name, description=desc)
        db.session.add(cat)
        categories[name] = cat
    db.session.flush()

    books_data = [
        ("BK-1001", "9780262046305", "Introduction to Algorithms", "Thomas H. Cormen", "MIT Press", "Computer Science", 2022, 6, "Comprehensive textbook covering modern algorithms and data structures."),
        ("BK-1002", "9780131103627", "The C Programming Language", "Brian W. Kernighan", "Prentice Hall", "Computer Science", 2015, 5, "Classic guide to C programming and systems-level problem solving."),
        ("BK-1003", "9781119800361", "Operating System Concepts", "Abraham Silberschatz", "Wiley", "Computer Science", 2021, 5, "Foundational coverage of processes, threads, memory, and file systems."),
        ("BK-1004", "9781491991732", "Flask Web Development", "Miguel Grinberg", "O'Reilly Media", "Web & Full Stack", 2018, 4, "Hands-on guide to building production web applications using Python and Flask."),
        ("BK-1005", "9781492052203", "Designing Data-Intensive Applications", "Martin Kleppmann", "O'Reilly Media", "Database & AI", 2019, 3, "Deep dive into distributed data systems, replication, and consistency."),
        ("BK-1006", "9780078022159", "Database System Concepts", "Henry F. Korth", "McGraw-Hill", "Database & AI", 2020, 6, "Relational algebra, SQL, query optimization, and transaction management."),
        ("BK-1007", "9781492032649", "Hands-On Machine Learning", "Aurélien Géron", "O'Reilly Media", "Database & AI", 2022, 4, "Practical machine learning with Scikit-Learn, Keras, and TensorFlow."),
        ("BK-1008", "9780132350884", "Clean Code", "Robert C. Martin", "Pearson", "Software Engineering", 2016, 5, "Best practices for writing readable, maintainable, and testable code."),
        ("BK-1009", "9780201633610", "Design Patterns", "Erich Gamma", "Addison-Wesley", "Software Engineering", 2017, 2, "Elements of reusable object-oriented software architecture."),
        ("BK-1010", "9780134757599", "Refactoring", "Martin Fowler", "Addison-Wesley", "Software Engineering", 2019, 3, "Improving the design of existing code safely and systematically."),
        ("BK-1011", "9781593279509", "Eloquent JavaScript", "Marijn Haverbeke", "No Starch Press", "Web & Full Stack", 2024, 4, "Modern introduction to JavaScript, DOM programming, and Node.js."),
        ("BK-1012", "9781492056355", "Fluent Python", "Luciano Ramalho", "O'Reilly Media", "Web & Full Stack", 2022, 2, "Clear, concise, and effective Python programming techniques."),
        ("BK-1013", "9781260091991", "Discrete Mathematics and Its Applications", "Kenneth H. Rosen", "McGraw-Hill", "Mathematics & Logic", 2019, 5, "Logic, combinatorics, graph theory, and discrete probability for CS."),
        ("BK-1014", "9781108470018", "Introduction to Linear Algebra", "Gilbert Strang", "Cambridge Press", "Mathematics & Logic", 2020, 4, "Vectors, matrices, eigenvalues, and applications in data science."),
        ("BK-1015", "9780132126953", "Computer Networks", "Andrew S. Tanenbaum", "Pearson", "Computer Science", 2021, 5, "Layered network protocols, routing, security, and modern internet architecture."),
    ]

    books = []
    for code, isbn, title, author, pub, cat_name, year, qty, desc in books_data:
        book = Book(
            book_code=code,
            isbn=isbn,
            title=title,
            author=author,
            publisher=pub,
            category_id=categories[cat_name].id,
            publication_year=year,
            total_quantity=qty,
            available_quantity=qty,
            description=desc,
        )
        db.session.add(book)
        books.append(book)
    db.session.flush()

    today = date.today()
    students_data = [
        ("MCA2025001", "Aarav Sharma", "aarav.sharma@college.edu", "9876543210", "Computer Applications", "MCA Semester 3", today - timedelta(days=180)),
        ("MCA2025002", "Priya Nair", "priya.nair@college.edu", "9876543211", "Computer Applications", "MCA Semester 3", today - timedelta(days=175)),
        ("MCA2025003", "Rohan Deshmukh", "rohan.deshmukh@college.edu", "9876543212", "Computer Applications", "MCA Semester 3", today - timedelta(days=170)),
        ("MCA2025004", "Sneha Iyer", "sneha.iyer@college.edu", "9876543213", "Computer Applications", "MCA Semester 1", today - timedelta(days=90)),
        ("MCA2025005", "Vikramaditya Rao", "vikram.rao@college.edu", "9876543214", "Computer Applications", "MCA Semester 1", today - timedelta(days=88)),
        ("MCA2025006", "Ananya Verma", "ananya.verma@college.edu", "9876543215", "Computer Applications", "MCA Semester 3", today - timedelta(days=160)),
        ("MCA2025007", "Karthik Menon", "karthik.menon@college.edu", "9876543216", "Data Science", "MCA AI & ML", today - timedelta(days=120)),
        ("MCA2025008", "Divya Patel", "divya.patel@college.edu", "9876543217", "Computer Applications", "MCA Semester 1", today - timedelta(days=75)),
        ("MCA2025009", "Siddharth Joshi", "siddharth.joshi@college.edu", "9876543218", "Cyber Security", "MCA Security", today - timedelta(days=110)),
        ("MCA2025010", "Meera Krishnan", "meera.krishnan@college.edu", "9876543219", "Data Science", "MCA AI & ML", today - timedelta(days=60)),
    ]

    students = []
    for sid, name, email, phone, dept, course, reg_date in students_data:
        student = Student(
            student_id=sid,
            full_name=name,
            email=email,
            phone=phone,
            department=dept,
            course=course,
            registration_date=reg_date,
        )
        db.session.add(student)
        students.append(student)
    db.session.flush()

    # Seed realistic issue and return history spanning recent months (for charts, overdue alerts, fine stats)
    returned_samples = [
        ("ISS-1001", students[0], books[0], today - timedelta(days=95), today - timedelta(days=81), today - timedelta(days=83), "Returned on time"),
        ("ISS-1002", students[1], books[3], today - timedelta(days=78), today - timedelta(days=64), today - timedelta(days=60), "Late return fine settled"),
        ("ISS-1003", students[2], books[4], today - timedelta(days=65), today - timedelta(days=51), today - timedelta(days=52), "Returned in good condition"),
        ("ISS-1004", students[3], books[7], today - timedelta(days=48), today - timedelta(days=34), today - timedelta(days=30), "4 days overdue fine paid"),
        ("ISS-1005", students[4], books[0], today - timedelta(days=40), today - timedelta(days=26), today - timedelta(days=27), "Completed semester assignment"),
        ("ISS-1006", students[5], books[6], today - timedelta(days=32), today - timedelta(days=18), today - timedelta(days=15), "3 days overdue fine paid"),
        ("ISS-1007", students[6], books[5], today - timedelta(days=25), today - timedelta(days=11), today - timedelta(days=11), "Returned on due date"),
    ]

    for code, stu, bk, iss_dt, due_dt, ret_dt, note in returned_samples:
        issue = Issue(
            issue_code=code,
            student_id=stu.id,
            book_id=bk.id,
            issue_date=iss_dt,
            due_date=due_dt,
            status="returned",
            notes=note,
            issued_by_id=admin.id,
        )
        db.session.add(issue)
        db.session.flush()

        late_days = max(0, (ret_dt - due_dt).days)
        fine_amount = round(late_days * settings.fine_per_day, 2)
        ret = ReturnRecord(
            issue_id=issue.id,
            return_date=ret_dt,
            late_days=late_days,
            fine_rate=settings.fine_per_day,
            fine_amount=fine_amount,
            fine_paid=True,
            remarks=note,
            processed_by_id=admin.id,
        )
        db.session.add(ret)

    # Active issues (some normal, some overdue, and low stock trigger on Design Patterns & Fluent Python)
    active_samples = [
        ("ISS-1008", students[0], books[8], today - timedelta(days=22), today - timedelta(days=8), "Overdue reference copy"),
        ("ISS-1009", students[1], books[11], today - timedelta(days=19), today - timedelta(days=5), "Exam preparation"),
        ("ISS-1010", students[7], books[0], today - timedelta(days=17), today - timedelta(days=3), "Algorithm lab reference"),
        ("ISS-1011", students[8], books[14], today - timedelta(days=6), today + timedelta(days=8), "Network security project"),
        ("ISS-1012", students[9], books[6], today - timedelta(days=4), today + timedelta(days=10), "ML mini-project"),
        ("ISS-1013", students[2], books[3], today - timedelta(days=2), today + timedelta(days=12), "Flask web architecture"),
    ]

    for code, stu, bk, iss_dt, due_dt, note in active_samples:
        if bk.available_quantity > 0:
            bk.available_quantity -= 1
            issue = Issue(
                issue_code=code,
                student_id=stu.id,
                book_id=bk.id,
                issue_date=iss_dt,
                due_date=due_dt,
                status="issued",
                notes=note,
                issued_by_id=admin.id,
            )
            db.session.add(issue)

    notifications = [
        Notification(
            title="Default Admin Security Notice",
            message="Please change the default demonstration password from Account Settings on your first login.",
            category="system",
            level="warning",
        ),
        Notification(
            title="Overdue Books Detected",
            message="3 issued books have crossed their due dates and are accruing overdue fines.",
            category="overdue",
            level="danger",
        ),
        Notification(
            title="Low Stock Alert",
            message="Design Patterns and Fluent Python are running low on available copies.",
            category="low_stock",
            level="warning",
        ),
        Notification(
            title="Recent Book Issued",
            message="Flask Web Development was issued to Rohan Deshmukh (MCA2025003).",
            category="issue",
            level="info",
        ),
    ]
    db.session.add_all(notifications)
    db.session.commit()
