import os
from uuid import uuid4
import re

from playwright.sync_api import Page, expect


BASE_URL = os.environ.get(
    "BASE_URL", "http://127.0.0.1:5000"
).rstrip("/")


def test_add_and_delete_book(page: Page):
    # A unique title keeps this test independent of existing books.
    title = f"A4 Test Book {uuid4().hex[:12]}"
    author = "E2E Test Author"
    isbn = "9780132350884"

    # Navigate through the existing web interface.
    page.goto(f"{BASE_URL}/")
    page.get_by_role("link", name="Books", exact=True).click()

    # Create a book with two copies.
    page.get_by_label("Title", exact=True).fill(title)
    page.get_by_label("Author", exact=True).fill(author)
    page.get_by_label("ISBN", exact=True).fill(isbn)
    page.get_by_label("Total Copies", exact=True).fill("2")
    page.get_by_role("button", name="Add Book", exact=True).click()

    # Check the newly created book's displayed details.
    book_row = page.get_by_role("row").filter(has_text=title)
    expect(book_row).to_be_visible()
    expect(book_row.get_by_role("cell", name=author, exact=True)).to_be_visible()
    expect(book_row.get_by_role("cell", name=isbn, exact=True)).to_be_visible()

    # The fifth and sixth columns show total and available copies.
    expect(book_row.get_by_role("cell").nth(4)).to_have_text("2")
    expect(book_row.get_by_role("cell").nth(5)).to_have_text("2")

    # Delete this book and confirm it stays absent after reloading.
    book_row.get_by_role("button", name="Delete", exact=True).click()
    expect(book_row).to_have_count(0)
    page.reload()
    expect(book_row).to_have_count(0)
    
def test_register_member_with_invalid_email(page: Page):
    name = f"A4 Invalid Email Member {uuid4().hex[:12]}"
    invalid_email = "not-an-email"

    page.goto(f"{BASE_URL}/")
    page.get_by_role("link", name="Members", exact=True).click()

    # Attempt registration with a valid name but invalid email.
    page.get_by_label("Name", exact=True).fill(name)
    email_field = page.get_by_label("Email", exact=True)
    email_field.fill(invalid_email)
    page.get_by_role("button", name="Add Member", exact=True).click()

    # The browser should flag the email field and retain the input.
    expect(email_field).to_be_focused()
    expect(email_field).to_have_value(invalid_email)

    assert email_field.evaluate(
        "(element) => element.validity.typeMismatch"
    ), "The browser should identify an invalid email format"

    assert email_field.evaluate(
        "(element) => element.validationMessage"
    ), "The browser should provide a validation message"

    # The rejected submission must not create a member.
    member_row = page.get_by_role("row").filter(has_text=name)
    expect(member_row).to_have_count(0)

    page.reload()
    expect(member_row).to_have_count(0)
    
def _create_book(page: Page, title: str) -> str:
    page.goto(f"{BASE_URL}/ui/books")
    page.get_by_label("Title", exact=True).fill(title)
    page.get_by_label("Author", exact=True).fill("E2E Test Author")
    page.get_by_label("ISBN", exact=True).fill("9780132350884")
    page.get_by_label("Total Copies", exact=True).fill("1")
    page.get_by_role("button", name="Add Book", exact=True).click()

    book_row = page.get_by_role("row").filter(has_text=title)
    expect(book_row).to_be_visible()
    return book_row.get_by_role("cell").nth(0).inner_text().strip()


def _create_member(page: Page, name: str, email: str) -> str:
    page.goto(f"{BASE_URL}/ui/members")
    page.get_by_label("Name", exact=True).fill(name)
    page.get_by_label("Email", exact=True).fill(email)
    page.get_by_role("button", name="Add Member", exact=True).click()

    member_row = page.get_by_role("row").filter(has_text=name)
    expect(member_row).to_be_visible()
    return member_row.get_by_role("cell").nth(0).inner_text().strip()


def _loans_for_book(page: Page, book_id: str):
    # Match the exact Book ID in the Loans table's second column.
    return page.get_by_role("row").filter(
        has=page.locator(
            "td:nth-child(2)",
            has_text=re.compile(rf"^{book_id}$"),
        )
    )


def test_checkout_and_return_book(page: Page):
    token = uuid4().hex[:12]
    title = f"A4 Checkout Book {token}"

    # Create all data needed by this test through the web interface.
    book_id = _create_book(page, title)
    member_id = _create_member(
        page,
        name=f"A4 Borrower {token}",
        email=f"a4-{token}@example.com",
    )

    page.goto(f"{BASE_URL}/ui/books")
    book_row = page.get_by_role("row").filter(has_text=title)
    expect(book_row.get_by_role("cell").nth(5)).to_have_text("1")

    # Check out the book.
    page.get_by_role("link", name="Loans", exact=True).click()
    page.get_by_label("Book ID", exact=True).fill(book_id)
    page.get_by_label("Member ID", exact=True).fill(member_id)
    page.get_by_role("button", name="Check Out", exact=True).click()

    loan_row = _loans_for_book(page, book_id)
    expect(loan_row).to_have_count(1)
    expect(loan_row.get_by_role("cell").nth(2)).to_have_text(member_id)
    expect(loan_row.get_by_role("cell").nth(5)).to_have_text("-")
    expect(
        loan_row.get_by_role("button", name="Return", exact=True)
    ).to_be_visible()

    # The only copy should now be unavailable.
    page.get_by_role("link", name="Books", exact=True).click()
    expect(book_row.get_by_role("cell").nth(5)).to_have_text("0")

    # Return the book and verify its loan record.
    page.get_by_role("link", name="Loans", exact=True).click()
    loan_row.get_by_role("button", name="Return", exact=True).click()

    expect(loan_row).to_have_count(1)
    expect(loan_row.get_by_role("cell").nth(5)).to_have_text(
        re.compile(r"^\d{4}-\d{2}-\d{2}$")
    )
    expect(
        loan_row.get_by_role("button", name="Return", exact=True)
    ).to_have_count(0)

    # Returning the book should restore its available copy.
    page.get_by_role("link", name="Books", exact=True).click()
    expect(book_row.get_by_role("cell").nth(5)).to_have_text("1")
    
def test_checkout_rejected_when_no_copies_available(page: Page):
    token = uuid4().hex[:12]
    title = f"A4 Unavailable Book {token}"

    # Create a one-copy book and two different members.
    book_id = _create_book(page, title)
    first_member_id = _create_member(
        page,
        name=f"A4 First Borrower {token}",
        email=f"a4-first-{token}@example.com",
    )
    second_member_id = _create_member(
        page,
        name=f"A4 Second Borrower {token}",
        email=f"a4-second-{token}@example.com",
    )

    # The first member borrows the only available copy.
    page.goto(f"{BASE_URL}/ui/loans")
    page.get_by_label("Book ID", exact=True).fill(book_id)
    page.get_by_label("Member ID", exact=True).fill(first_member_id)
    page.get_by_role("button", name="Check Out", exact=True).click()

    loan_rows = _loans_for_book(page, book_id)
    expect(loan_rows).to_have_count(1)
    expect(loan_rows.get_by_role("cell").nth(2)).to_have_text(
        first_member_id
    )
    original_loan_id = (
        loan_rows.get_by_role("cell").nth(0).inner_text().strip()
    )

    page.get_by_role("link", name="Books", exact=True).click()
    book_row = page.get_by_role("row").filter(has_text=title)
    expect(book_row.get_by_role("cell").nth(5)).to_have_text("0")

    # Another member attempts to borrow the unavailable book.
    page.get_by_role("link", name="Loans", exact=True).click()
    page.get_by_label("Book ID", exact=True).fill(book_id)
    page.get_by_label("Member ID", exact=True).fill(second_member_id)
    page.get_by_role("button", name="Check Out", exact=True).click()

    expect(page.locator("body")).to_have_text("No copies available")

    # Only the original member's loan should exist.
    page.goto(f"{BASE_URL}/ui/loans")
    expect(loan_rows).to_have_count(1)
    expect(loan_rows.get_by_role("cell").nth(0)).to_have_text(
        original_loan_id
    )
    expect(loan_rows.get_by_role("cell").nth(2)).to_have_text(
        first_member_id
    )
    expect(loan_rows.get_by_role("cell").nth(5)).to_have_text("-")

    # The rejected checkout must not change the book's counts.
    page.get_by_role("link", name="Books", exact=True).click()
    expect(book_row.get_by_role("cell").nth(4)).to_have_text("1")
    expect(book_row.get_by_role("cell").nth(5)).to_have_text("0")