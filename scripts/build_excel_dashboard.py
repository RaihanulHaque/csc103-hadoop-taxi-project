"""
Builds a presentation-ready Excel workbook (csc103_taxi_analysis.xlsx)
from the exported Hive query outputs, including formatted tables and
embedded Bar & Line charts for every guided and extension query.
"""
import os
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.utils import get_column_letter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(BASE_DIR, "outputs")
XLSX_PATH = os.path.join(OUT_DIR, "csc103_taxi_analysis.xlsx")

HEADER_FILL = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
HEADER_FONT = Font(color="FFFFFF", bold=True, size=11)
TITLE_FONT = Font(color="1F4E78", bold=True, size=14)
SUBTITLE_FONT = Font(color="44546A", italic=True, size=10)
ALT_FILL = PatternFill(start_color="F2F6FA", end_color="F2F6FA", fill_type="solid")
THIN_BORDER = Border(
    left=Side(style="thin", color="D9D9D9"),
    right=Side(style="thin", color="D9D9D9"),
    top=Side(style="thin", color="D9D9D9"),
    bottom=Side(style="thin", color="D9D9D9"),
)

def load_tsv(filename: str) -> pd.DataFrame:
    df = pd.read_csv(os.path.join(OUT_DIR, filename), sep="\t")
    # Clean any Hive table alias prefixes like "s.day_type" -> "day_type"
    df.columns = [c.split(".")[-1] for c in df.columns]
    return df

def write_df_sheet(wb: Workbook, title: str, subtitle: str, sheet_name: str, df: pd.DataFrame):
    ws = wb.create_sheet(title=sheet_name)
    ws["A1"] = title
    ws["A1"].font = TITLE_FONT
    ws["A2"] = subtitle
    ws["A2"].font = SUBTITLE_FONT

    start_row = 4
    # Header row
    for col_idx, col_name in enumerate(df.columns, start=1):
        cell = ws.cell(row=start_row, column=col_idx, value=col_name)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = THIN_BORDER

    # Data rows
    for row_idx, row in enumerate(df.itertuples(index=False), start=start_row + 1):
        for col_idx, val in enumerate(row, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=val)
            cell.border = THIN_BORDER
            if row_idx % 2 == 1:
                cell.fill = ALT_FILL
            if isinstance(val, (int, float)):
                cell.alignment = Alignment(horizontal="right")
            else:
                cell.alignment = Alignment(horizontal="left")

    # Auto-fit columns
    for col_idx, col_name in enumerate(df.columns, start=1):
        max_len = max(
            len(str(col_name)),
            *(len(str(v)) for v in df.iloc[:, col_idx - 1].values)
        )
        ws.column_dimensions[get_column_letter(col_idx)].width = min(max_len + 4, 28)

    return ws, start_row, start_row + len(df)

def main():
    wb = Workbook()
    # Sheet 1: Executive Summary
    ws_sum = wb.active
    ws_sum.title = "Executive_Summary"
    ws_sum["A1"] = "CSC 103 Final Project: Big Data Analysis Pipeline with Hadoop & Hive"
    ws_sum["A1"].font = TITLE_FONT
    ws_sum["A2"] = "Automated Pipeline Summary, Data Quality Audit, and Independent Extension Findings"
    ws_sum["A2"].font = SUBTITLE_FONT

    summary_rows = [
        ("Section", "Metric / Component", "Result / Finding"),
        ("Pipeline Storage", "HDFS Primary Dataset", "/user/student/taxi_project/raw_data/nyc_taxi_sample.csv (101,000 rows)"),
        ("Pipeline Storage", "HDFS Secondary Dataset (Task A)", "/user/student/taxi_project/weather_data/nyc_hourly_weather_shifts.csv (759 rows >= 500)"),
        ("Data Cleaning", "ny_taxi_raw -> ny_taxi_clean", "101,000 raw rows -> 100,350 clean rows (650 anomalies removed: 500 null passengers, 100 zero distance, 50 negative totals)"),
        ("Guided Query 1", "Passenger Trends", "Solo riders account for 80,130 trips (79.9%); avg tip is consistent at $1.98-$1.99 across all group sizes."),
        ("Guided Query 2", "Peak Hours", "Hourly pickup volume ranges from 4,104 to 4,267 trips/hr (peak at Hour 0 with 4,267 pickups)."),
        ("Guided Query 3", "High-Value Routes", "All 24 hours exceed $20.00 avg fare, peaking at Hours 4 and 11 ($22.23 avg fare)."),
        ("Task A (Join)", "ny_taxi_clean JOIN nyc_weather_shifts", "100,350 / 100,350 trips matched (100% join coverage across Clear, Cloudy, Rain, Snow, Freezing Rain)."),
        ("Task B (H1)", "Winter Weather & Shift Revenue Yield", "Severe Winter Evening Rush yields $38.57 surge-adjusted avg total (+57.7% vs Dry Midday $24.46); Evening & Morning Rush rank #1/#2 in every weather tier."),
        ("Task B (H2)", "Weekend & Group Tipping / Distance Tiers", "Distance tier dominates revenue ($37.3x Long vs $10.6x Short). Tip % stays near the 9.03% global baseline (~8.68%-9.29%), peaking in Weekend Group Long trips (9.29%)."),
    ]
    for r_idx, row in enumerate(summary_rows, start=4):
        for c_idx, val in enumerate(row, start=1):
            cell = ws_sum.cell(row=r_idx, column=c_idx, value=val)
            cell.border = THIN_BORDER
            if r_idx == 4:
                cell.fill = HEADER_FILL
                cell.font = HEADER_FONT
            elif r_idx % 2 == 1:
                cell.fill = ALT_FILL
            cell.alignment = Alignment(wrap_text=True, vertical="top")

    ws_sum.column_dimensions["A"].width = 20
    ws_sum.column_dimensions["B"].width = 36
    ws_sum.column_dimensions["C"].width = 85

    # Sheet 2: Q1 Passenger Trends
    df_q1 = load_tsv("q1_passenger_trends.tsv")
    ws_q1, s_row, e_row = write_df_sheet(
        wb, "Guided Query 1: Passenger Trends",
        "Trip volume and average tip amount grouped by passenger_count",
        "Q1_Passenger_Trends", df_q1
    )
    c1 = BarChart()
    c1.title = "Total Trips by Passenger Count"
    c1.y_axis.title = "Total Trips"
    c1.x_axis.title = "Passenger Count"
    c1.add_data(Reference(ws_q1, min_col=2, min_row=s_row, max_row=e_row), titles_from_data=True)
    c1.set_categories(Reference(ws_q1, min_col=1, min_row=s_row + 1, max_row=e_row))
    c1.legend = None
    c1.width = 14
    c1.height = 9
    ws_q1.add_chart(c1, "E4")

    # Sheet 3: Q2 Peak Hours (sorted 0-23 from taxi_results.txt)
    df_q2 = load_tsv("taxi_results.txt")
    ws_q2, s_row, e_row = write_df_sheet(
        wb, "Guided Query 2: Hourly Pickup Volume (taxi_results.txt)",
        "Total pickups by hour of day (0-23) exported from Hive",
        "Q2_Peak_Hours", df_q2
    )
    c2 = LineChart()
    c2.title = "Hourly Taxi Pickups (0-23h)"
    c2.y_axis.title = "Total Pickups"
    c2.x_axis.title = "Pickup Hour"
    c2.add_data(Reference(ws_q2, min_col=2, min_row=s_row, max_row=e_row), titles_from_data=True)
    c2.set_categories(Reference(ws_q2, min_col=1, min_row=s_row + 1, max_row=e_row))
    c2.legend = None
    c2.width = 18
    c2.height = 10
    ws_q2.add_chart(c2, "D4")

    # Sheet 4: Q3 High-Value Routes
    df_q3 = load_tsv("q3_high_value_routes.tsv").sort_values("pickup_hour")
    ws_q3, s_row, e_row = write_df_sheet(
        wb, "Guided Query 3: High-Value Routes (Avg Fare > $20)",
        "Average fare amount by pickup hour where AVG(fare_amount) > 20.0",
        "Q3_High_Value_Routes", df_q3
    )
    c3 = BarChart()
    c3.title = "Average Fare by Pickup Hour ($)"
    c3.y_axis.title = "Avg Fare ($)"
    c3.x_axis.title = "Pickup Hour"
    c3.add_data(Reference(ws_q3, min_col=2, min_row=s_row, max_row=e_row), titles_from_data=True)
    c3.set_categories(Reference(ws_q3, min_col=1, min_row=s_row + 1, max_row=e_row))
    c3.legend = None
    c3.width = 18
    c3.height = 10
    ws_q3.add_chart(c3, "D4")

    # Sheet 5: Task A Weather Join Summary
    df_ta = load_tsv("task_a_weather_join_summary.tsv")
    ws_ta, s_row, e_row = write_df_sheet(
        wb, "Task A: Weather & Shift Dataset Multi-Table JOIN",
        "ny_taxi_clean INNER JOIN nyc_weather_shifts (759 hourly records)",
        "TaskA_Weather_Join", df_ta
    )
    c4 = BarChart()
    c4.title = "Matched Taxi Trips by Weather Condition"
    c4.y_axis.title = "Trips"
    c4.x_axis.title = "Weather Condition"
    c4.add_data(Reference(ws_ta, min_col=2, min_row=s_row, max_row=e_row), titles_from_data=True)
    c4.set_categories(Reference(ws_ta, min_col=1, min_row=s_row + 1, max_row=e_row))
    c4.legend = None
    c4.width = 15
    c4.height = 9
    ws_ta.add_chart(c4, "G4")

    # Sheet 6: Task B Hypothesis 1
    df_h1 = load_tsv("task_b_hypothesis1_weather_shifts.tsv")
    df_h1.insert(0, "weather_shift_label", df_h1["weather_severity"] + " | " + df_h1["driver_shift"])
    ws_h1, s_row, e_row = write_df_sheet(
        wb, "Task B - Hypothesis 1: Weather Severity & Driver Shift Revenue",
        "Compound HiveQL: Multi-table JOIN + CTE + Nested CASE + RANK()/SUM() Window Functions",
        "TaskB_Hypothesis1", df_h1
    )
    c5 = BarChart()
    c5.title = "Avg Surge-Adjusted Total ($) by Weather & Shift"
    c5.y_axis.title = "Avg Surge-Adjusted Total ($)"
    c5.add_data(Reference(ws_h1, min_col=7, min_row=s_row, max_row=e_row), titles_from_data=True)
    c5.set_categories(Reference(ws_h1, min_col=1, min_row=s_row + 1, max_row=e_row))
    c5.legend = None
    c5.width = 20
    c5.height = 11
    ws_h1.add_chart(c5, "A22")

    # Sheet 7: Task B Hypothesis 2
    df_h2 = load_tsv("task_b_hypothesis2_segments_benchmark.tsv")
    df_h2.insert(0, "segment_label", df_h2["day_type"] + " | " + df_h2["passenger_segment"] + " | " + df_h2["distance_tier"])
    ws_h2, s_row, e_row = write_df_sheet(
        wb, "Task B - Hypothesis 2: Weekend/Group Tipping & Distance Tiers",
        "Compound HiveQL: Subquery Global Benchmark + Nested CASE + DENSE_RANK()/AVG() Window Functions",
        "TaskB_Hypothesis2", df_h2
    )
    c6 = BarChart()
    c6.title = "Avg Total Revenue ($) by Rider Segment & Distance Tier"
    c6.y_axis.title = "Avg Total ($)"
    c6.add_data(Reference(ws_h2, min_col=9, min_row=s_row, max_row=e_row), titles_from_data=True)
    c6.set_categories(Reference(ws_h2, min_col=1, min_row=s_row + 1, max_row=e_row))
    c6.legend = None
    c6.width = 22
    c6.height = 11
    ws_h2.add_chart(c6, "A25")

    wb.save(XLSX_PATH)
    print(f"Successfully generated Excel dashboard: {XLSX_PATH}")

if __name__ == "__main__":
    main()
