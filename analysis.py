from generate_data import build_dataset
data = build_dataset()

# TODO: Complete Part B using the exact task requirements in the assignment.
# Work in small steps: day_part(), lookup dictionaries, segment_stats(),
# segment tables, 32 cluster/day-part cells, bottleneck reconciliation,
# stage/category diagnosis, and weekly comparison.
# Use only Python's standard library. Do not paste invented output into README.

# Part B - Task 1: Day parts

# Part B - Task 2: Store and category lookups

# Build cluster lookup
cluster_lookup = {}

for cluster in data["clusters"]:
    cluster_lookup[cluster["cluster_id"]] = (
        cluster["cluster_name"],
        cluster["city"]
    )

# Build store lookup
store_lookup = {}

for store in data["dark_stores"]:
    cluster_name, city = cluster_lookup[store["cluster_id"]]

    store_lookup[store["store_id"]] = (
        store["store_name"],
        cluster_name,
        city
    )

# Build category lookup
category_lookup = {}

for category in data["categories"]:
    category_lookup[category["category_id"]] = category["category_name"]

# Find stores that have orders
stores_with_orders = set()

for order in data["orders"]:
    stores_with_orders.add(order["store_id"])

# Print stores with zero orders
print("\nSTORES WITH ZERO ORDERS")

for store_id in store_lookup:
    if store_id not in stores_with_orders:
        print(store_lookup[store_id])

print("Total orders loaded:", len(data["orders"]))

def day_part(hour):
    if 6 <= hour <= 10:
        return "Morning"
    elif 11 <= hour <= 15:
        return "Afternoon"
    elif 16 <= hour <= 20:
        return "Evening"
    else:
        return "Late night"


# Test day_part function
hours = [6, 10, 11, 15, 16, 20, 21, 23]

print("\nDAY PART TEST")
for hour in hours:
    print(hour, "=", day_part(hour))


# Check stored day_part values
mismatch_count = 0

for order in data["orders"]:
    if order["day_part"] != day_part(order["order_hour"]):
        mismatch_count += 1

print("Day part mismatches:", mismatch_count)

# Part B - Task 3: Segment statistics

def segment_stats(rows):
    n = len(rows)

    if n == 0:
        return (0, 0, 0, 0, None)

    delivery_times = []
    compliant_count = 0
    frequency = {}

    for order in rows:
        minutes = order["delivery_minutes"]
        delivery_times.append(minutes)

        if minutes <= 10:
            compliant_count += 1

        frequency[minutes] = frequency.get(minutes, 0) + 1

    compliance_pct = (compliant_count / n) * 100

    mean_delivery = sum(delivery_times) / n

    variance = sum(
        (x - mean_delivery) ** 2 for x in delivery_times
    ) / n

    std_dev = variance ** 0.5

    max_frequency = max(frequency.values())

    mode = min(
        value for value, count in frequency.items()
        if count == max_frequency
    )

    return (
        n,
        round(compliance_pct, 1),
        round(mean_delivery, 2),
        round(std_dev, 2),
        mode
    )


# Test statistics on all orders
overall_stats = segment_stats(data["orders"])

print("\nOVERALL SEGMENT STATISTICS")
print(overall_stats)


# Check compliance mismatches
compliance_mismatches = 0

for order in data["orders"]:
    calculated = order["delivery_minutes"] <= 10

    if calculated != order["within_10_min"]:
        compliance_mismatches += 1

print("Compliance mismatches:", compliance_mismatches)

# Part B - Task 4: Segment analysis

from collections import defaultdict


def print_segment_table(title, groups):
    print("\n" + title)
    print("-" * 85)
    print("{:<30} {:>8} {:>12} {:>12} {:>12} {:>8}".format(
        "Segment", "Orders", "Compliance", "Mean", "Std Dev", "Mode"
    ))

    for name in sorted(groups):
        stats = segment_stats(groups[name])

        print("{:<30} {:>8} {:>11.1f}% {:>12.2f} {:>12.2f} {:>8}".format(
            str(name), stats[0], stats[1], stats[2],
            stats[3], stats[4]
        ))


# Group by order hour
hour_groups = defaultdict(list)

# Group by cluster
cluster_groups = defaultdict(list)

# Group by category
category_groups = defaultdict(list)

# Group by day part
daypart_groups = defaultdict(list)


for order in data["orders"]:
    hour_groups[order["order_hour"]].append(order)

    store_name, cluster_name, city = store_lookup[order["store_id"]]
    cluster_groups[cluster_name].append(order)

    category_name = category_lookup[order["category_id"]]
    category_groups[category_name].append(order)

    daypart_groups[order["day_part"]].append(order)


# Print all four segment tables
print_segment_table("HOURLY ANALYSIS", hour_groups)
print_segment_table("CLUSTER ANALYSIS", cluster_groups)
print_segment_table("CATEGORY ANALYSIS", category_groups)
print_segment_table("DAY PART ANALYSIS", daypart_groups)


# Lowest and highest compliance among hours with at least 100 orders
eligible_hours = []

for hour in hour_groups:
    stats = segment_stats(hour_groups[hour])

    if stats[0] >= 100:
        eligible_hours.append((hour, stats[1]))

lowest_hour = min(eligible_hours, key=lambda x: x[1])
highest_hour = max(eligible_hours, key=lambda x: x[1])

print("\nHOURLY COMPLIANCE EXTREMES (100+ ORDERS)")
print("Lowest:", lowest_hour)
print("Highest:", highest_hour)

# Part B - Task 5: Cluster and day-part bottlenecks

cell_groups = defaultdict(list)

for order in data["orders"]:
    store_name, cluster_name, city = store_lookup[order["store_id"]]
    key = (cluster_name, order["day_part"])
    cell_groups[key].append(order)


print("\nALL 32 CLUSTER-DAY PART CELLS")
print("-" * 100)
print("{:<32} {:<15} {:>8} {:>12} {:>12}".format(
    "Cluster", "Day Part", "Orders", "Compliance", "Late Orders"
))

qualifying_cells = []
nonqualifying_cells = []

for key in sorted(cell_groups):
    rows = cell_groups[key]
    stats = segment_stats(rows)

    late_orders = stats[0] - sum(
        1 for order in rows if order["delivery_minutes"] <= 10
    )

    print("{:<32} {:<15} {:>8} {:>11.1f}% {:>12}".format(
        key[0], key[1], stats[0], stats[1], late_orders
    ))

    if stats[0] >= 100:
        qualifying_cells.append((key, stats, late_orders))
    else:
        nonqualifying_cells.append((key, stats, late_orders))


print("\nQUALIFYING CELL COUNT:", len(qualifying_cells))

# Sort by lowest compliance
qualifying_cells.sort(key=lambda x: (x[1][1], x[0]))

print("\nTOP THREE BOTTLENECK PATTERNS")

for rank, item in enumerate(qualifying_cells[:3], start=1):
    key, stats, late_orders = item

    print(
        rank,
        key,
        "Orders:", stats[0],
        "Compliance:", stats[1],
        "Late orders:", late_orders
    )


# Lowest compliance among nonqualifying cells
if nonqualifying_cells:
    lowest_nonqualifying = min(
        nonqualifying_cells,
        key=lambda x: (x[1][1], x[0])
    )

    print("\nLOWEST NONQUALIFYING CELL")
    print(lowest_nonqualifying)



# Part B - Task 7: Stage and category diagnosis

# Calculate overall average picking and riding times
overall_pick_mean = sum(
    order["pick_minutes"] for order in data["orders"]
) / len(data["orders"])

overall_ride_mean = sum(
    order["ride_minutes"] for order in data["orders"]
) / len(data["orders"])


print("\nTASK 7: STAGE AND CATEGORY DIAGNOSIS")
print("Overall mean pick time:", round(overall_pick_mean, 2))
print("Overall mean ride time:", round(overall_ride_mean, 2))


# Analyse the top three bottleneck patterns
for key, stats, late_orders in qualifying_cells[:3]:

    cluster_name, day_part_name = key
    rows = cell_groups[key]

    n = len(rows)

    cell_pick_mean = sum(
        order["pick_minutes"] for order in rows
    ) / n

    cell_ride_mean = sum(
        order["ride_minutes"] for order in rows
    ) / n

    pick_excess = cell_pick_mean - overall_pick_mean
    ride_excess = cell_ride_mean - overall_ride_mean

    # Identify the slow stage
    if pick_excess >= 0.5 and pick_excess > ride_excess:
        stage = "picking"
    elif ride_excess >= 0.5 and ride_excess > pick_excess:
        stage = "riding"
    else:
        stage = "neither"

    print("\nBOTTLENECK:", cluster_name, "-", day_part_name)
    print("Orders:", n)
    print("Mean pick time:", round(cell_pick_mean, 2))
    print("Pick excess:", round(pick_excess, 2))
    print("Mean ride time:", round(cell_ride_mean, 2))
    print("Ride excess:", round(ride_excess, 2))
    print("Slow stage:", stage)

    # Analyse categories within this cell
    category_groups_in_cell = {}

    for order in rows:
        category_name = category_lookup[order["category_id"]]

        if category_name not in category_groups_in_cell:
            category_groups_in_cell[category_name] = []

        category_groups_in_cell[category_name].append(order)

    cell_compliance = (
        sum(1 for order in rows
            if order["delivery_minutes"] <= 10) / n
    ) * 100

    category_driven = False
    category_results = []

    print("\nCATEGORY ANALYSIS")
    print("{:<25} {:>8} {:>12} {:>12}".format(
        "Category", "Orders", "Compliance", "Gap"
    ))

    for category_name, category_rows in sorted(
        category_groups_in_cell.items()
    ):
        category_n = len(category_rows)

        if category_n >= 20:
            category_compliant = sum(
                1 for order in category_rows
                if order["delivery_minutes"] <= 10
            )

            category_compliance = (
                category_compliant / category_n
            ) * 100

            gap = cell_compliance - category_compliance

            print("{:<25} {:>8} {:>11.1f}% {:>11.1f}".format(
                category_name,
                category_n,
                category_compliance,
                gap
            ))

            if gap >= 20:
                category_driven = True
                category_results.append(
                    (category_name, category_rows)
                )

    print("Category-driven:", "yes" if category_driven else "no")

    # Compare picking time for category-driven categories
    if category_driven:
        for category_name, category_rows in category_results:

            other_orders = [
                order for order in rows
                if order["category_id"] != category_rows[0]["category_id"]
            ]

            category_pick_mean = sum(
                order["pick_minutes"] for order in category_rows
            ) / len(category_rows)

            other_pick_mean = sum(
                order["pick_minutes"] for order in other_orders
            ) / len(other_orders)

            print("Category:", category_name)
            print("Category mean pick time:",
                  round(category_pick_mean, 2))
            print("Other orders mean pick time:",
                  round(other_pick_mean, 2))

# Part B - Task 8: Early vs Later Week Comparison

print("\nTASK 8: CITY-WISE COMPLIANCE DECLINE")

# The three bottleneck patterns identified in Task 5
bottleneck_patterns = {
    ("Andheri-Bandra West", "Evening"),
    ("Whitefield-Marathahalli", "Morning"),
    ("Koramangala-HSR", "Afternoon")
}

def compare_periods(rows, city_name, label):

    early = [
        order for order in rows
        if order["order_week"] in (1, 2)
    ]

    late = [
        order for order in rows
        if order["order_week"] in (7, 8)
    ]

    early_n = len(early)
    late_n = len(late)

    early_compliance = (
        sum(1 for order in early
            if order["delivery_minutes"] <= 10) / early_n * 100
        if early_n else 0
    )

    late_compliance = (
        sum(1 for order in late
            if order["delivery_minutes"] <= 10) / late_n * 100
        if late_n else 0
    )

    fall = early_compliance - late_compliance

    print("\nCity:", city_name, "|", label)
    print("Weeks 1-2:", early_n,
          "orders | Compliance:", round(early_compliance, 1), "%")
    print("Weeks 7-8:", late_n,
          "orders | Compliance:", round(late_compliance, 1), "%")
    print("Compliance fall:", round(fall, 1), "percentage points")


# Group all orders by city
city_groups = {}

for order in data["orders"]:
    store_name, cluster_name, city_name = store_lookup[order["store_id"]]

    if city_name not in city_groups:
        city_groups[city_name] = []

    city_groups[city_name].append(order)


# Compare all orders and orders outside bottleneck patterns
for city_name, city_orders in sorted(city_groups.items()):

    compare_periods(city_orders, city_name, "ALL ORDERS")

    outside_orders = []

    for order in city_orders:
        store_name, cluster_name, city = store_lookup[order["store_id"]]

        pattern = (cluster_name, order["day_part"])

        if pattern not in bottleneck_patterns:
            outside_orders.append(order)

    compare_periods(
        outside_orders,
        city_name,
        "OUTSIDE THREE BOTTLENECK PATTERNS"
    )

