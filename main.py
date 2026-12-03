from drafter import *
from dataclasses import dataclass
from bakery import assert_equal

# --- 1. Configuration Constants ---

SUBSYSTEM_OPTIONS = [
    "Mechanical / Structural",
    "Drivetrain / Motion",
    "Electrical / Power",
    "Electronics / Controls",
    "Sensors & Instrumentation",
    "Pneumatics / Hydraulics",
    "Thermal / Cooling",
    "Hardware / Fasteners",
    "Enclosure / Aesthetics",
    "Safety",
    "Tools & Consumables",
    "Other"
]

MATERIAL_OPTIONS = [
    "Aluminum",
    "Steel (Mild / Carbon)",
    "Stainless Steel",
    "Titanium",
    "Brass / Bronze",
    "Copper",
    "Plastic (ABS / PLA / PETG)",
    "Acrylic / Polycarbonate",
    "Nylon / Delrin (Acetal)",
    "Carbon Fiber / Composite",
    "Fiberglass",
    "Rubber / Silicone",
    "Wood / Plywood / MDF",
    "Glass / Ceramic",
    "Electronic Component / PCB",
    "Other"
]

STATUS_OPTIONS = ["Not Purchased", "Ordered", "Received", "Needs Reorder"]
STATUS_ICONS = {
    "Not Purchased": "❌",
    "Ordered": "🚚",
    "Received": "✅",
    "Needs Reorder": "🔄"
}
PURCHASED_STATUSES = ["Ordered", "Received"]

# --- 2. Dataclasses ---

@dataclass
class Part:
    name: str
    material: str
    weight: float
    cost: float
    quantity: int
    subsystem: str = "Other"
    status: str = "Not Purchased"
    vendor: str = ""
    url: str = ""
    notes: str = ""

@dataclass
class Project:
    name: str
    parts: list[Part]
    budget: float
    max_weight: float
    current_filter: str
    current_sort: str
    current_search: str
    status_message: str
    editing_part_name: str = ""
    show_purchased: bool = True
    group_by_subsystem: bool = True

@dataclass
class State:
    projects: list[Project]
    current_project_name: str
    global_message: str
    total_projects_created: int

# --- 3. Helper Functions ---

def get_current_project(state: State) -> Project:
    """
    Retrieves the currently active project from the application state based on
    current_project_name. Returns the Project object if found, otherwise None.
    """
    for p in state.projects:
        if p.name == state.current_project_name:
            return p
    return None

def render_part_block(part: Part, part_index: int) -> list:
    """
    Builds a cleanly formatted list of Drafter UI elements representing a single
    part entry in the inventory, using its list index for a valid SelectBox identifier.
    """
    icon = STATUS_ICONS.get(part.status, "📦")
    total_cost = part.cost * part.quantity
    total_weight = part.weight * part.quantity

    block = [
        Div([Text(f"📦 {part.name.upper()}  |  {part.material}  •  {part.subsystem}")]),
        Div([
            Text(
                f"      Qty: {part.quantity}  |  "
                f"Unit: ${part.cost:.2f} / {part.weight:.2f} lbs  |  "
                f"Total: ${total_cost:.2f} / {total_weight:.2f} lbs"
            )
        ]),
        Div([
            Text(f"      {icon} Status: "),
            SelectBox(f"status_{part_index}", STATUS_OPTIONS, part.status)
        ])
    ]

    if part.vendor or part.url:
        vendor_str = part.vendor if part.vendor else "N/A"
        url_str = f"  |  Link: {part.url}" if part.url else ""
        block.append(Div([Text(f"      🛒 Vendor: {vendor_str}{url_str}")]))

    if part.notes:
        block.append(Div([Text(f"      📝 Notes: {part.notes}")]))

    block.append(Div([Text("──────────────────────────────────────────────────")]))
    return block

# --- 4. Routes & Pages ---

@route
def index(state: State, **kwargs) -> Page:
    """
    Renders the main Projects Hub page where users can view all existing projects,
    open or delete a project, or create a new project.
    """
    content = [
        Header("📂 Projects Hub", 2),
        Div([Text(f"Total Projects Created (Lifetime): {state.total_projects_created}")])
    ]

    if state.global_message:
        content.extend([
            HorizontalRule(),
            Div([Text(f"⚠️ {state.global_message}")])
        ])

    content.extend([
        HorizontalRule(),
        Header("📁 Manage Existing Projects", 3)
    ])

    if len(state.projects) > 0:
        project_names = [p.name for p in state.projects]
        default_selection = (
            state.current_project_name
            if state.current_project_name in project_names
            else project_names[0]
        )

        content.extend([
            Div([
                Text("Select Project: "),
                SelectBox("selected_project", project_names, default_selection)
            ]),
            Div([
                Button("Open Project", open_project_action),
                Button("Delete Project", delete_project_action)
            ])
        ])
    else:
        content.append(Div([Text("No projects yet. Create one below to get started!")]))

    content.extend([
        HorizontalRule(),
        Header("➕ Create a New Project", 3),
        Div([
            Text("Project Name: "),
            TextBox("new_project_name", ""),
            Button("Create Project", create_project_action)
        ]),
        HorizontalRule(),
        Div([Button("ℹ️ About This Tool", about_route)])
    ])

    return Page(state, content)

@route
def create_project_action(state: State, new_project_name: str, **kwargs) -> Page:
    """
    Validates and creates a new project with default settings, adds it to the state's
    project list, updates the active project, and navigates to its dashboard.
    """
    cleaned_name = new_project_name.strip()
    if not cleaned_name:
        state.global_message = "Project name cannot be empty."
        return index(state)

    for p in state.projects:
        if p.name == cleaned_name:
            state.global_message = f"Project '{cleaned_name}' already exists."
            return index(state)

    new_project = Project(
        name=cleaned_name,
        parts=[],
        budget=1000.0,
        max_weight=50.0,
        current_filter="All",
        current_sort="Name (A-Z)",
        current_search="",
        status_message="",
        editing_part_name="",
        show_purchased=True,
        group_by_subsystem=True
    )
    state.projects.append(new_project)
    state.current_project_name = cleaned_name
    state.global_message = ""
    state.total_projects_created += 1
    return project_dashboard(state)

@route
def open_project_action(state: State, selected_project: str, **kwargs) -> Page:
    """
    Updates the state's active project name to the user's selection and routes them
    to that project's dashboard.
    """
    state.current_project_name = selected_project
    state.global_message = ""
    return project_dashboard(state)

@route
def delete_project_action(state: State, selected_project: str, **kwargs) -> Page:
    """
    Removes the specified project from the state's list of projects and clears the
    active project selection if the currently opened project was deleted.
    """
    state.projects = [p for p in state.projects if p.name != selected_project]
    state.global_message = f"Project '{selected_project}' was deleted."
    if state.current_project_name == selected_project:
        state.current_project_name = ""
    return index(state)

@route
def project_dashboard(state: State, **kwargs) -> Page:
    """
    Renders the overview dashboard for the currently active project, displaying
    aggregate metrics (parts, weight, budget) and sectioned navigation actions.
    """
    project = get_current_project(state)
    if not project:
        return index(state)

    total_parts = sum(part.quantity for part in project.parts)
    total_weight = sum(part.weight * part.quantity for part in project.parts)
    total_cost = sum(part.cost * part.quantity for part in project.parts)
    total_spent = sum(
        part.cost * part.quantity
        for part in project.parts
        if part.status in PURCHASED_STATUSES
    )

    budget_icon = "🔴" if total_cost > project.budget else "✅"
    weight_icon = "🔴" if total_weight > project.max_weight else "✅"

    content = [Header(f"📊 Dashboard: {project.name}", 2)]

    if project.status_message:
        content.append(Div([Text(f"🔔 {project.status_message}")]))

    content.extend([
        HorizontalRule(),
        Header("📈 Project Overview", 3),
        Div([Text(f"  • Parts: {len(project.parts)} unique line item(s) ({total_parts} total units)")]),
        Div([Text(f"  • {weight_icon} Combined Weight: {total_weight:.2f} lbs / {project.max_weight:.2f} lbs")]),
        Div([Text(f"  • {budget_icon} Projected Cost: ${total_cost:.2f} / ${project.budget:.2f} (${total_spent:.2f} spent)")]),

        HorizontalRule(),
        Header("🧭 Quick Actions", 3),
        Div([
            Button("📋 View Inventory", inventory_route),
            Button("➕ Add New Part", add_part_form_route),
            Button("💰 Calculator & Limits", calculator_route)
        ]),

        HorizontalRule(),
        Div([Button("🔙 Back to Projects Hub", index)])
    ])
    return Page(state, content)

@route
def inventory_route(state: State, **kwargs) -> Page:
    """
    Displays the active project's parts inventory organized into clear sections:
    summary metrics, search/filter/sort controls, subsystem-grouped parts list,
    and part management actions.
    """
    project = get_current_project(state)
    if not project:
        return index(state)

    total_spent = sum(p.cost * p.quantity for p in project.parts if p.status in PURCHASED_STATUSES)
    total_projected = sum(p.cost * p.quantity for p in project.parts)
    total_weight = sum(p.weight * p.quantity for p in project.parts)
    remaining_budget = project.budget - total_projected

    # --- Top Header & Navigation ---
    content = [
        Header(f"📋 Inventory: {project.name}", 2),
        Div([
            Button("🔙 Back to Dashboard", project_dashboard),
            Button("➕ Add New Part", add_part_form_route),
            Button("💰 Calculator & Limits", calculator_route)
        ])
    ]

    # --- Alerts & Status Messages ---
    alerts = []
    if total_projected > project.budget:
        alerts.append(Div([Text(f"🔴 WARNING: Project budget exceeded by ${abs(remaining_budget):.2f}!")]))
    if total_weight > project.max_weight:
        alerts.append(Div([Text(f"🔴 WARNING: Weight limit exceeded by {total_weight - project.max_weight:.2f} lbs!")]))
    if project.status_message:
        alerts.append(Div([Text(f"🔔 {project.status_message}")]))

    if alerts:
        content.append(HorizontalRule())
        content.extend(alerts)

    # --- Filter & Sort Logic (preserving original list index for each part) ---
    indexed_parts = list(enumerate(project.parts))

    if project.current_search:
        query = project.current_search.lower()
        indexed_parts = [
            (idx, p) for idx, p in indexed_parts
            if query in p.name.lower() or query in p.material.lower() or query in p.vendor.lower()
        ]

    if project.current_filter != "All":
        indexed_parts = [(idx, p) for idx, p in indexed_parts if p.subsystem == project.current_filter]

    if not project.show_purchased:
        indexed_parts = [(idx, p) for idx, p in indexed_parts if p.status not in PURCHASED_STATUSES]

    if project.current_sort == "Cost (High to Low)":
        indexed_parts.sort(key=lambda item: item[1].cost * item[1].quantity, reverse=True)
    elif project.current_sort == "Cost (Low to High)":
        indexed_parts.sort(key=lambda item: item[1].cost * item[1].quantity)
    elif project.current_sort == "Weight (High to Low)":
        indexed_parts.sort(key=lambda item: item[1].weight * item[1].quantity, reverse=True)
    elif project.current_sort == "Material":
        indexed_parts.sort(key=lambda item: item[1].material.lower())
    elif project.current_sort == "Subsystem":
        indexed_parts.sort(key=lambda item: (item[1].subsystem.lower(), item[1].name.lower()))
    else:
        indexed_parts.sort(key=lambda item: item[1].name.lower())

    visible_units = sum(p.quantity for _, p in indexed_parts)

    # --- Section 1: Financial & Weight Summary ---
    content.extend([
        HorizontalRule(),
        Header("📊 Inventory Summary", 3),
        Div([Text(f"  • Showing: {len(indexed_parts)} of {len(project.parts)} part(s) ({visible_units} total units)")]),
        Div([
            Text(
                f"  • Budget: ${total_spent:.2f} spent  |  "
                f"${total_projected:.2f} projected / ${project.budget:.2f} limit  |  "
                f"${remaining_budget:.2f} remaining"
            )
        ]),
        Div([Text(f"  • Weight: {total_weight:.2f} lbs / {project.max_weight:.2f} lbs limit")])
    ])

    # --- Section 2: Search, Filter & Sort Controls ---
    filter_choices = ["All"] + list(SUBSYSTEM_OPTIONS)
    if project.current_filter not in filter_choices:
        filter_choices.append(project.current_filter)

    sort_choices = [
        "Name (A-Z)",
        "Cost (High to Low)",
        "Cost (Low to High)",
        "Weight (High to Low)",
        "Material",
        "Subsystem"
    ]
    current_sort = project.current_sort if project.current_sort in sort_choices else "Name (A-Z)"

    content.extend([
        HorizontalRule(),
        Header("🔍 Search, Filter & Sort", 3),
        Div([
            Text("Search: "), TextBox("search_query", project.current_search),
            Text("   Subsystem: "), SelectBox("filter_subsystem", filter_choices, project.current_filter),
            Text("   Sort By: "), SelectBox("sort_by", sort_choices, current_sort)
        ]),
        Div([
            CheckBox("show_purchased", project.show_purchased),
            Text(" Show Ordered/Received   "),
            CheckBox("group_by_subsystem", project.group_by_subsystem),
            Text(" Section by Subsystem   "),
            Button("Apply View", update_inventory_view_action)
        ])
    ])

    # --- Section 3: Parts List ---
    content.extend([
        HorizontalRule(),
        Header("📦 Parts List", 3)
    ])

    if not project.parts:
        content.append(Div([Text("No parts added to this project yet. Click 'Add New Part' above to begin.")]))
    elif not indexed_parts:
        content.append(Div([Text("No parts match your current search or filter settings.")]))
    else:
        if project.group_by_subsystem:
            grouped_parts = {}
            for idx, p in indexed_parts:
                grouped_parts.setdefault(p.subsystem, []).append((idx, p))

            for subsystem_name in sorted(grouped_parts.keys()):
                group = grouped_parts[subsystem_name]
                group_cost = sum(p.cost * p.quantity for _, p in group)
                group_weight = sum(p.weight * p.quantity for _, p in group)
                content.append(
                    Header(
                        f"▸ {subsystem_name}  ({len(group)} item(s) — ${group_cost:.2f} | {group_weight:.2f} lbs)",
                        4
                    )
                )
                for idx, p in group:
                    content.extend(render_part_block(p, idx))
        else:
            for idx, p in indexed_parts:
                content.extend(render_part_block(p, idx))

        content.append(Div([Button("💾 Save Status Changes", save_statuses_action)]))

    # --- Section 4: Manage Individual Parts ---
    if project.parts:
        part_names = [p.name for p in project.parts]
        content.extend([
            HorizontalRule(),
            Header("⚙️ Manage a Part", 3),
            Div([
                Text("Select Part: "),
                SelectBox("selected_part_name", part_names, part_names[0])
            ]),
            Div([
                Button("✏️ Edit Part", edit_part_setup_action),
                Button("📄 Duplicate Part", duplicate_part_action),
                Button("🗑️ Remove Part", remove_part_action)
            ])
        ])

    return Page(state, content)

@route
def save_statuses_action(state: State, **kwargs) -> Page:
    """
    Parses dynamic kwargs corresponding to index-based part status select boxes
    (status_0, status_1, etc.) and updates each part's purchase status.
    """
    project = get_current_project(state)
    if not project:
        return index(state)

    updated_count = 0
    for key, value in kwargs.items():
        if key.startswith("status_"):
            idx_str = key.replace("status_", "", 1)
            if idx_str.isdigit():
                idx = int(idx_str)
                if 0 <= idx < len(project.parts):
                    if project.parts[idx].status != str(value):
                        project.parts[idx].status = str(value)
                        updated_count += 1

    project.status_message = f"Updated status for {updated_count} part(s)."
    return inventory_route(state)

@route
def update_inventory_view_action(
    state: State,
    search_query: str,
    filter_subsystem: str,
    sort_by: str,
    show_purchased: bool,
    group_by_subsystem: bool,
    **kwargs
) -> Page:
    """
    Updates the active project's search, subsystem filter, sorting, and grouping
    preferences on the inventory page.
    """
    project = get_current_project(state)
    if not project:
        return index(state)

    project.current_search = search_query.strip()
    project.current_filter = filter_subsystem
    project.current_sort = sort_by
    project.show_purchased = show_purchased
    project.group_by_subsystem = group_by_subsystem
    project.status_message = "View preferences updated."
    return inventory_route(state)

@route
def duplicate_part_action(state: State, selected_part_name: str, **kwargs) -> Page:
    """
    Finds the selected part in the active project and creates a uniquely named copy
    of it (appending ' (Copy)' or a numbered copy suffix), adding it to the inventory.
    """
    project = get_current_project(state)
    if not project:
        return index(state)

    part_to_copy = next((p for p in project.parts if p.name == selected_part_name), None)
    if part_to_copy:
        existing_names = {p.name for p in project.parts}
        copy_name = f"{part_to_copy.name} (Copy)"
        counter = 2
        while copy_name in existing_names:
            copy_name = f"{part_to_copy.name} (Copy {counter})"
            counter += 1

        new_part = Part(
            name=copy_name,
            material=part_to_copy.material,
            weight=part_to_copy.weight,
            cost=part_to_copy.cost,
            quantity=part_to_copy.quantity,
            subsystem=part_to_copy.subsystem,
            status="Not Purchased",
            vendor=part_to_copy.vendor,
            url=part_to_copy.url,
            notes=part_to_copy.notes
        )
        project.parts.append(new_part)
        project.status_message = f"Duplicated '{selected_part_name}' as '{copy_name}'."
    return inventory_route(state)

@route
def remove_part_action(state: State, selected_part_name: str, **kwargs) -> Page:
    """
    Deletes the selected part from the active project's inventory.
    """
    project = get_current_project(state)
    if not project:
        return index(state)

    project.parts = [p for p in project.parts if p.name != selected_part_name]
    project.status_message = f"'{selected_part_name}' was successfully removed."
    return inventory_route(state)

@route
def edit_part_setup_action(state: State, selected_part_name: str, **kwargs) -> Page:
    """
    Sets the active project's 'editing_part_name' state to match the user's selection
    and redirects them to the dedicated edit part page.
    """
    project = get_current_project(state)
    if not project:
        return index(state)

    project.editing_part_name = selected_part_name
    project.status_message = ""
    return edit_part_page(state)

@route
def edit_part_page(state: State, **kwargs) -> Page:
    """
    Renders a sectioned form page prepopulated with a specific part's data, allowing
    the user to modify its classification, metrics, and sourcing notes.
    """
    project = get_current_project(state)
    if not project:
        return index(state)

    part_to_edit = next((p for p in project.parts if p.name == project.editing_part_name), None)
    if not part_to_edit:
        project.status_message = "Error: Could not find the selected part."
        return inventory_route(state)

    subsystem_choices = list(SUBSYSTEM_OPTIONS)
    if part_to_edit.subsystem not in subsystem_choices:
        subsystem_choices.append(part_to_edit.subsystem)

    material_choices = list(MATERIAL_OPTIONS)
    if part_to_edit.material not in material_choices:
        material_choices.append(part_to_edit.material)

    content = [Header(f"✏️ Edit Part: {part_to_edit.name}", 2)]

    if project.status_message:
        content.append(Div([Text(f"🔔 {project.status_message}")]))

    content.extend([
        HorizontalRule(),
        Header("1. Identification & Classification", 3),
        Div([Text("Part Name: "), TextBox("part_name", part_to_edit.name)]),
        Div([Text("Subsystem: "), SelectBox("part_subsystem", subsystem_choices, part_to_edit.subsystem)]),
        Div([Text("Material: "), SelectBox("part_material", material_choices, part_to_edit.material)]),

        HorizontalRule(),
        Header("2. Quantity & Metrics (Per Unit)", 3),
        Div([Text("Quantity: "), TextBox("part_quantity", str(part_to_edit.quantity))]),
        Div([Text("Weight (lbs): "), TextBox("part_weight", str(part_to_edit.weight))]),
        Div([Text("Cost ($): "), TextBox("part_cost", str(part_to_edit.cost))]),

        HorizontalRule(),
        Header("3. Sourcing & Notes (Optional)", 3),
        Div([Text("Vendor: "), TextBox("part_vendor", part_to_edit.vendor)]),
        Div([Text("URL: "), TextBox("part_url", part_to_edit.url)]),
        Div([Text("Notes / Tolerances: "), TextBox("part_notes", part_to_edit.notes)]),

        HorizontalRule(),
        Div([
            Button("💾 Save Changes", update_part_action),
            Button("Cancel", inventory_route)
        ])
    ])

    return Page(state, content)

@route
def update_part_action(
    state: State,
    part_name: str,
    part_subsystem: str,
    part_quantity: str,
    part_weight: str,
    part_cost: str,
    part_material: str,
    part_vendor: str,
    part_url: str,
    part_notes: str,
    **kwargs
) -> Page:
    """
    Validates form submissions from the edit part page and updates the data of
    the currently targeted part. Redirects back to inventory upon success.
    """
    project = get_current_project(state)
    if not project:
        return index(state)

    cleaned_name = part_name.strip()
    if not cleaned_name:
        project.status_message = "Error: Part name cannot be empty."
        return edit_part_page(state)

    try:
        weight_val = float(part_weight)
        cost_val = float(part_cost)
        quantity_val = int(part_quantity)
    except ValueError:
        project.status_message = "Error: Quantity must be a whole number, and weight/cost must be valid numbers."
        return edit_part_page(state)

    if weight_val < 0 or cost_val < 0 or quantity_val < 1:
        project.status_message = "Error: Weight/cost cannot be negative, and quantity must be at least 1."
        return edit_part_page(state)

    for p in project.parts:
        if p.name == project.editing_part_name:
            p.name = cleaned_name
            p.subsystem = part_subsystem
            p.material = part_material
            p.weight = weight_val
            p.cost = cost_val
            p.quantity = quantity_val
            p.vendor = part_vendor.strip()
            p.url = part_url.strip()
            p.notes = part_notes.strip()
            break

    project.status_message = f"'{cleaned_name}' has been updated."
    project.editing_part_name = ""
    return inventory_route(state)

@route
def add_part_form_route(state: State, **kwargs) -> Page:
    """
    Renders a sectioned form page allowing a user to input classification, metrics,
    and sourcing details to create a brand new part for the active project.
    """
    project = get_current_project(state)
    if not project:
        return index(state)

    content = [Header(f"➕ Add Component to {project.name}", 2)]

    if project.status_message:
        content.append(Div([Text(f"🔔 {project.status_message}")]))

    content.extend([
        HorizontalRule(),
        Header("1. Identification & Classification", 3),
        Div([Text("Part Name: "), TextBox("part_name", "")]),
        Div([Text("Subsystem: "), SelectBox("part_subsystem", SUBSYSTEM_OPTIONS, SUBSYSTEM_OPTIONS[0])]),
        Div([Text("Material: "), SelectBox("part_material", MATERIAL_OPTIONS, MATERIAL_OPTIONS[0])]),

        HorizontalRule(),
        Header("2. Quantity & Metrics (Per Unit)", 3),
        Div([Text("Quantity: "), TextBox("part_quantity", "1")]),
        Div([Text("Weight (lbs): "), TextBox("part_weight", "")]),
        Div([Text("Cost ($): "), TextBox("part_cost", "")]),

        HorizontalRule(),
        Header("3. Sourcing & Notes (Optional)", 3),
        Div([Text("Vendor: "), TextBox("part_vendor", "")]),
        Div([Text("URL: "), TextBox("part_url", "")]),
        Div([Text("Notes / Tolerances: "), TextBox("part_notes", "")]),

        HorizontalRule(),
        Div([
            Button("💾 Save Part", add_part_action),
            Button("Cancel", inventory_route)
        ])
    ])

    return Page(state, content)

@route
def add_part_action(
    state: State,
    part_name: str,
    part_subsystem: str,
    part_quantity: str,
    part_weight: str,
    part_cost: str,
    part_material: str,
    part_vendor: str,
    part_url: str,
    part_notes: str,
    **kwargs
) -> Page:
    """
    Validates form submissions from the add part page, creates a new Part object,
    and appends it to the active project's parts list.
    """
    project = get_current_project(state)
    if not project:
        return index(state)

    cleaned_name = part_name.strip()
    if not cleaned_name:
        project.status_message = "Error: Part name cannot be empty."
        return add_part_form_route(state)

    try:
        weight_val = float(part_weight)
        cost_val = float(part_cost)
        quantity_val = int(part_quantity)
    except ValueError:
        project.status_message = "Error: Quantity must be a whole number, and weight/cost must be valid numbers."
        return add_part_form_route(state)

    if weight_val < 0 or cost_val < 0 or quantity_val < 1:
        project.status_message = "Error: Weight/cost cannot be negative, and quantity must be at least 1."
        return add_part_form_route(state)

    project.parts.append(Part(
        name=cleaned_name,
        material=part_material,
        weight=weight_val,
        cost=cost_val,
        quantity=quantity_val,
        subsystem=part_subsystem,
        status="Not Purchased",
        vendor=part_vendor.strip(),
        url=part_url.strip(),
        notes=part_notes.strip()
    ))
    project.status_message = f"Successfully added {quantity_val}x {cleaned_name}."
    return inventory_route(state)

@route
def calculator_route(state: State, **kwargs) -> Page:
    """
    Displays the active project's budget and weight limits compared to accumulated
    totals from the inventory, along with a sectioned form to update those limits.
    """
    project = get_current_project(state)
    if not project:
        return index(state)

    total_cost = sum(p.cost * p.quantity for p in project.parts)
    total_weight = sum(p.weight * p.quantity for p in project.parts)
    remaining_budget = project.budget - total_cost
    remaining_weight = project.max_weight - total_weight

    budget_status = (
        f"🔴 WARNING: Budget exceeded by ${abs(remaining_budget):.2f}!"
        if total_cost > project.budget
        else f"✅ Within budget (${remaining_budget:.2f} remaining)."
    )
    weight_status = (
        f"🔴 WARNING: Weight exceeded by {abs(remaining_weight):.2f} lbs!"
        if total_weight > project.max_weight
        else f"✅ Within weight limit ({remaining_weight:.2f} lbs remaining)."
    )

    content = [Header(f"💰 Calculator & Limits: {project.name}", 2)]

    if project.status_message:
        content.append(Div([Text(f"🔔 {project.status_message}")]))

    content.extend([
        HorizontalRule(),
        Header("📊 Current Status", 3),
        Div([Text(budget_status)]),
        Div([Text(weight_status)]),
        Div([Text(f"  • Total Projected Expenditure: ${total_cost:.2f} / ${project.budget:.2f}")]),
        Div([Text(f"  • Total Weight: {total_weight:.2f} lbs / {project.max_weight:.2f} lbs")]),

        HorizontalRule(),
        Header("⚙️ Update Project Limits", 3),
        Div([Text("New Budget ($): "), TextBox("new_budget", str(project.budget))]),
        Div([Text("New Weight Limit (lbs): "), TextBox("new_weight", str(project.max_weight))]),
        Div([Button("💾 Update Limits", update_limits_action)]),

        HorizontalRule(),
        Div([
            Button("🔙 Back to Dashboard", project_dashboard),
            Button("📋 View Inventory", inventory_route)
        ])
    ])

    return Page(state, content)

@route
def update_limits_action(state: State, new_budget: str, new_weight: str, **kwargs) -> Page:
    """
    Validates and updates the budget and maximum weight limits for the active project,
    providing feedback if invalid or negative values are submitted.
    """
    project = get_current_project(state)
    if not project:
        return index(state)

    try:
        budget_val = float(new_budget)
        weight_val = float(new_weight)
        if budget_val < 0 or weight_val < 0:
            project.status_message = "Error: Limits cannot be negative."
        else:
            project.budget = budget_val
            project.max_weight = weight_val
            project.status_message = "Project limits updated."
    except ValueError:
        project.status_message = "Error: Please enter valid numbers for budget and weight limits."

    return calculator_route(state)

@route
def about_route(state: State, **kwargs) -> Page:
    """
    Renders an informational page describing the purpose and key features of the tool.
    """
    return Page(
        state,
        [
            Header("ℹ️ About This Tool", 2),
            HorizontalRule(),
            Header("Purpose", 3),
            Div([Text("This tool helps engineers track parts, materials, subsystems, budgets, and weight limits for their builds.")]),
            HorizontalRule(),
            Header("Key Features", 3),
            Div([Text("  • Manage multiple projects from a single hub.")]),
            Div([Text("  • Organize parts by subsystem and material with search, filtering, and sorting.")]),
            Div([Text("  • Track purchase statuses alongside projected vs. actual spending.")]),
            Div([Text("  • Monitor live budget and weight limit warnings.")]),
            HorizontalRule(),
            Div([Button("🔙 Back to Projects Hub", index)])
        ]
    )

# --- 5. Unit Testing Block ---

def run_tests() -> None:
    """
    Executes automated unit tests via bakery assertions to verify core state
    mutations and action functions behave correctly.
    """
    test_state = State(
        projects=[Project("Alpha", [], 100.0, 50.0, "All", "Name (A-Z)", "", "", "", True, True)],
        current_project_name="Alpha",
        global_message="",
        total_projects_created=1
    )
    assert_equal(get_current_project(test_state).name, "Alpha")

    new_state = State([], "", "", 0)
    create_project_action(new_state, "Beta")
    assert_equal(len(new_state.projects), 1)

    open_project_action(test_state, "Charlie")
    assert_equal(test_state.current_project_name, "Charlie")

    test_state.current_project_name = "Alpha"
    update_limits_action(test_state, "5000.5", "150.0")
    assert_equal(test_state.projects[0].budget, 5000.5)
    assert_equal(test_state.projects[0].max_weight, 150.0)

    update_inventory_view_action(
        test_state, "motor", "Drivetrain / Motion", "Cost (High to Low)", False, True
    )
    assert_equal(test_state.projects[0].current_search, "motor")
    assert_equal(test_state.projects[0].current_filter, "Drivetrain / Motion")
    assert_equal(test_state.projects[0].show_purchased, False)
    assert_equal(test_state.projects[0].group_by_subsystem, True)

    test_state.projects[0].parts.append(
        Part("metal", "Aluminum", 9.0, 10.0, 1, "Mechanical / Structural")
    )
    duplicate_part_action(test_state, "metal")
    assert_equal(len(test_state.projects[0].parts), 2)
    assert_equal(test_state.projects[0].parts[1].name, "metal (Copy)")

    save_statuses_action(test_state, status_1="Ordered")
    assert_equal(test_state.projects[0].parts[1].status, "Ordered")

run_tests()

# --- 6. Initial State & Server Start ---

initial_state = State(
    projects=[],
    current_project_name="",
    global_message="Welcome! Select or create a project to begin.",
    total_projects_created=0
)
start_server(initial_state)
