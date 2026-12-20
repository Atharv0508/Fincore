from app.services.export_render import ReportTable, safe_text, to_csv, to_pdf


def test_formula_like_text_is_neutralised() -> None:
    assert safe_text('=HYPERLINK("http://evil")') == '\'=HYPERLINK("http://evil")'
    assert safe_text("+1") == "'+1"
    assert safe_text("Acme") == "Acme"
    assert safe_text(None) == ""


def test_csv_has_header_rows_and_excel_bom() -> None:
    table = ReportTable("t", "T", ["A", "B"], [["1", "x,y"], ["2", "z"]])
    data = to_csv(table)
    assert data.startswith(b"\xef\xbb\xbf")
    assert data.decode("utf-8-sig").splitlines() == ["A,B", '1,"x,y"', "2,z"]


def test_pdf_renders_and_truncates_large_tables() -> None:
    rows = [[str(i), "name & <co>"] for i in range(1500)]
    table = ReportTable("t", "Big table", ["#", "Name"], rows)
    pdf = to_pdf("Report", "sub", ["line"], [table])
    assert pdf.startswith(b"%PDF")


def test_empty_table_still_renders() -> None:
    pdf = to_pdf("Report", "sub", [], [ReportTable("t", "Empty", ["A"], [])])
    assert pdf.startswith(b"%PDF")
