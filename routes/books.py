from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import login_required
from sqlalchemy import or_
from forms import BookForm, CategoryForm
from models import Book, Category, Issue, Settings, db
from routes import create_notification

books_bp = Blueprint("books", __name__)


def _next_book_code() -> str:
    last_book = Book.query.order_by(Book.id.desc()).first()
    next_num = 1001 + (last_book.id if last_book else 0)
    candidate = f"BK-{next_num}"
    while Book.query.filter_by(book_code=candidate).first():
        next_num += 1
        candidate = f"BK-{next_num}"
    return candidate


@books_bp.route("/books")
@login_required
def list_books():
    page = request.args.get("page", 1, type=int)
    search = request.args.get("q", "", type=str).strip()
    category_id = request.args.get("category_id", 0, type=int)
    stock_filter = request.args.get("stock", "", type=str).strip()
    settings = Settings.get_settings()

    query = Book.query.join(Category)

    if search:
        pattern = f"%{search}%"
        query = query.filter(
            or_(
                Book.title.ilike(pattern),
                Book.author.ilike(pattern),
                Book.isbn.ilike(pattern),
                Book.book_code.ilike(pattern),
                Book.publisher.ilike(pattern),
            )
        )

    if category_id:
        query = query.filter(Book.category_id == category_id)

    if stock_filter == "available":
        query = query.filter(Book.available_quantity > 0)
    elif stock_filter == "low":
        query = query.filter(Book.available_quantity <= settings.low_stock_threshold)
    elif stock_filter == "out":
        query = query.filter(Book.available_quantity == 0)

    pagination = query.order_by(Book.created_at.desc(), Book.id.desc()).paginate(
        page=page,
        per_page=current_app.config["ITEMS_PER_PAGE"],
        error_out=False,
    )
    categories = Category.query.order_by(Category.name.asc()).all()

    return render_template(
        "books.html",
        books=pagination.items,
        pagination=pagination,
        categories=categories,
        search=search,
        selected_category=category_id,
        stock_filter=stock_filter,
    )


@books_bp.route("/books/add", methods=["GET", "POST"])
@login_required
def add_book():
    form = BookForm()
    categories = Category.query.order_by(Category.name.asc()).all()
    form.category_id.choices = [(c.id, c.name) for c in categories]

    if request.method == "GET" and not form.book_code.data:
        form.book_code.data = _next_book_code()

    if not categories:
        flash("Please create at least one book category before adding books.", "warning")
        return redirect(url_for("books.manage_categories"))

    if form.validate_on_submit():
        book_code = form.book_code.data.strip().upper()
        isbn = form.isbn.data.strip()

        if Book.query.filter_by(book_code=book_code).first():
            flash(f"Book ID '{book_code}' already exists.", "danger")
        elif Book.query.filter_by(isbn=isbn).first():
            flash(f"A book with ISBN '{isbn}' already exists.", "danger")
        else:
            book = Book(
                book_code=book_code,
                isbn=isbn,
                title=form.title.data.strip(),
                author=form.author.data.strip(),
                publisher=form.publisher.data.strip(),
                category_id=form.category_id.data,
                publication_year=form.publication_year.data,
                total_quantity=form.total_quantity.data,
                available_quantity=form.total_quantity.data,
                description=(form.description.data or "").strip(),
            )
            db.session.add(book)
            create_notification(
                "New Book Added",
                f"Added '{book.title}' ({book.book_code}) with {book.total_quantity} copies.",
                category="book",
                level="success",
            )
            db.session.commit()
            flash(f"Book '{book.title}' added to catalog successfully.", "success")
            return redirect(url_for("books.list_books"))

    return render_template("add_book.html", form=form, is_edit=False)


@books_bp.route("/books/<int:book_id>")
@login_required
def book_detail(book_id: int):
    book = Book.query.get_or_404(book_id)
    issues = (
        Issue.query.filter_by(book_id=book.id)
        .order_by(Issue.issue_date.desc(), Issue.id.desc())
        .all()
    )
    return render_template("book_detail.html", book=book, issues=issues)


@books_bp.route("/books/<int:book_id>/edit", methods=["GET", "POST"])
@login_required
def edit_book(book_id: int):
    book = Book.query.get_or_404(book_id)
    form = BookForm(obj=book)
    categories = Category.query.order_by(Category.name.asc()).all()
    form.category_id.choices = [(c.id, c.name) for c in categories]

    if form.validate_on_submit():
        book_code = form.book_code.data.strip().upper()
        isbn = form.isbn.data.strip()
        issued_copies = book.issued_count

        if Book.query.filter(Book.book_code == book_code, Book.id != book.id).first():
            flash(f"Book ID '{book_code}' belongs to another book.", "danger")
        elif Book.query.filter(Book.isbn == isbn, Book.id != book.id).first():
            flash(f"ISBN '{isbn}' belongs to another book.", "danger")
        elif form.total_quantity.data < issued_copies:
            flash(
                f"Total quantity cannot be less than currently issued copies ({issued_copies}).",
                "danger",
            )
        else:
            book.book_code = book_code
            book.isbn = isbn
            book.title = form.title.data.strip()
            book.author = form.author.data.strip()
            book.publisher = form.publisher.data.strip()
            book.category_id = form.category_id.data
            book.publication_year = form.publication_year.data
            book.total_quantity = form.total_quantity.data
            book.available_quantity = form.total_quantity.data - issued_copies
            book.description = (form.description.data or "").strip()

            create_notification(
                "Book Updated",
                f"Catalog details for '{book.title}' ({book.book_code}) were updated.",
                category="book",
                level="info",
            )
            db.session.commit()
            flash(f"Book '{book.title}' updated successfully.", "success")
            return redirect(url_for("books.book_detail", book_id=book.id))

    return render_template("add_book.html", form=form, book=book, is_edit=True)


@books_bp.route("/books/<int:book_id>/delete", methods=["POST"])
@login_required
def delete_book(book_id: int):
    book = Book.query.get_or_404(book_id)
    if book.issues.filter_by(status="issued").count() > 0:
        flash(f"Cannot delete '{book.title}' because copies are currently issued.", "danger")
        return redirect(url_for("books.list_books"))

    if book.issues.count() > 0:
        flash(
            f"Cannot delete '{book.title}' because it has historical issue/return records in the audit log.",
            "warning",
        )
        return redirect(url_for("books.list_books"))

    title = book.title
    db.session.delete(book)
    create_notification("Book Removed", f"Removed '{title}' from library catalog.", category="book", level="warning")
    db.session.commit()
    flash(f"Book '{title}' deleted successfully.", "success")
    return redirect(url_for("books.list_books"))


@books_bp.route("/categories", methods=["GET", "POST"])
@login_required
def manage_categories():
    form = CategoryForm()
    if form.validate_on_submit():
        name = form.name.data.strip()
        if Category.query.filter(Category.name.ilike(name)).first():
            flash(f"Category '{name}' already exists.", "danger")
        else:
            cat = Category(name=name, description=(form.description.data or "").strip())
            db.session.add(cat)
            db.session.commit()
            flash(f"Category '{name}' created successfully.", "success")
            return redirect(url_for("books.manage_categories"))

    categories = Category.query.order_by(Category.name.asc()).all()
    return render_template("categories.html", form=form, categories=categories)


@books_bp.route("/categories/<int:category_id>/delete", methods=["POST"])
@login_required
def delete_category(category_id: int):
    category = Category.query.get_or_404(category_id)
    if category.books.count() > 0:
        flash(f"Cannot delete '{category.name}' while books are assigned to it.", "danger")
    else:
        name = category.name
        db.session.delete(category)
        db.session.commit()
        flash(f"Category '{name}' deleted.", "success")
    return redirect(url_for("books.manage_categories"))
