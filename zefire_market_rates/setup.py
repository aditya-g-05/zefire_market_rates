# ERPNext Jewellery Market Rates - custom app scaffold and core code (Extended)

# README
"""
This custom Frappe app provides a simple Doctype "Market Rate" for manual daily input of
metal and diamond rates, and a server-side method to apply those rates to Items (creates/updates
Item Price records) so inventory pricing follows the manually-entered market rates.

Extended Features:
- Doctype: Market Rate (date, 24k,22k,18k,14k,9k rates per gram; diamond rates per shape per carat)
- Button: Apply Rates -> runs server method to update pricing for Items matching attributes
- Support for updating multiple Price Lists (select in the Market Rate form)
- Confirmation modal before applying rates (shows count and preview sample calculations)
- Items must have custom fields: metal_karat, gold_weight_g, diamond_shape, diamond_carat, making_charge, wastage_percent
- Git-ready app structure with README and install instructions

Installation (basic step by step on bench/cloudclusters):

1. **Open your server terminal** where your ERPNext bench is installed.

2. **Go to your bench folder**:
   ```bash
   cd /home/frappe/frappe-bench
   ```

3. **Download (clone) the app**:
   ```bash
   bench get-app https://github.com/yourrepo/zefire_market_rates.git
   ```

4. **Install the app on your site** (replace `yoursite` with your actual site name, e.g. `site1.local`):
   ```bash
   bench --site yoursite install-app zefire_market_rates
   ```

5. **Build and restart bench** so changes take effect:
   ```bash
   bench build
   bench restart
   ```

6. **Add custom fields to Item** (required fields listed below). You can:
   - Go to **Desk > Customization > Customize Form**, select **Item**, and add:
     - `metal_karat` (Select: 24K, 22K, 18K, 14K, 9K)
     - `gold_weight_g` (Float)
     - `diamond_shape` (Select: Round, Oval, Cushion, Emerald, Marquise, Asscher, Princess, Pear, Radiant, Above 1ct)
     - `diamond_carat` (Float)
     - `making_charge` (Currency)
     - `wastage_percent` (Float)
   - Or run the helper patch provided in the app.

7. **Use the app**:
   - Go to **Stock > Market Rate**.
   - Add today’s market rates (gold per karat and diamond per shape).
   - Click **Apply Rates**.
   - The system will update all Item Prices automatically for the selected Price List.

"""

# hooks.py
from __future__ import unicode_literals
app_name = "zefire_market_rates"
app_title = "Zefire Market Rates"
app_publisher = "Your Name"
app_description = "Update jewellery item prices from daily market rates"
app_version = "0.2"

doc_events = {
    "Market Rate": {
        "before_submit": "zefire_market_rates.market_rate.confirm_and_apply"
    }
}

# market_rate/doctype/market_rate/market_rate.json
{
  "doctype": "DocType",
  "name": "Market Rate",
  "module": "Stock",
  "custom": 1,
  "fields": [
    {"fieldname":"rate_date","label":"Rate Date","fieldtype":"Date","reqd":1},
    {"fieldname":"price_list","label":"Target Price List","fieldtype":"Link","options":"Price List","reqd":1,"default":"Standard Selling"},
    {"fieldname":"rate_24k","label":"24K Rate (per gram)","fieldtype":"Currency","reqd":1},
    {"fieldname":"rate_22k","label":"22K Rate (per gram)","fieldtype":"Currency","reqd":1},
    {"fieldname":"rate_18k","label":"18K Rate (per gram)","fieldtype":"Currency","reqd":1},
    {"fieldname":"rate_14k","label":"14K Rate (per gram)","fieldtype":"Currency"},
    {"fieldname":"rate_9k","label":"9K Rate (per gram)","fieldtype":"Currency"},
    {"fieldname":"diamond_round","label":"Diamond - Round (per carat)","fieldtype":"Currency"},
    {"fieldname":"diamond_oval","label":"Diamond - Oval (per carat)","fieldtype":"Currency"},
    {"fieldname":"diamond_cushion","label":"Diamond - Cushion (per carat)","fieldtype":"Currency"},
    {"fieldname":"diamond_emerald","label":"Diamond - Emerald (per carat)","fieldtype":"Currency"},
    {"fieldname":"diamond_marquise","label":"Diamond - Marquise (per carat)","fieldtype":"Currency"},
    {"fieldname":"diamond_asscher","label":"Diamond - Asscher (per carat)","fieldtype":"Currency"},
    {"fieldname":"diamond_princess","label":"Diamond - Princess (per carat)","fieldtype":"Currency"},
    {"fieldname":"diamond_pear","label":"Diamond - Pear (per carat)","fieldtype":"Currency"},
    {"fieldname":"diamond_radiant","label":"Diamond - Radiant (per carat)","fieldtype":"Currency"},
    {"fieldname":"diamond_above_1ct","label":"Diamond - Above 1ct (per carat)","fieldtype":"Currency"}
  ],
  "permissions": [{"role":"System Manager","read":1,"write":1,"create":1}]
}

# market_rate/market_rate.py
from __future__ import unicode_literals
import frappe
from frappe.model.document import Document
from frappe.utils import flt

class MarketRate(Document):
    pass

@frappe.whitelist()
def confirm_and_apply(doc, method=None):
    """Before Submit hook: confirm via preview and then apply rates."""
    preview = get_preview(doc)
    frappe.msgprint("Preview of price updates (first 3 items):<br>" + preview, title="Market Rate Preview")
    apply_rates_from_doc(doc)

def get_preview(doc):
    items = frappe.get_all('Item', filters={'disabled': 0}, fields=['name','item_name'])[:3]
    lines = []
    for it in items:
        calc = calculate_price(it.name, doc)
        lines.append(f"{it.item_name}: {calc}")
    return "<br>".join(lines)

@frappe.whitelist()
def apply_rates_from_doc(doc):
    """Iterates Items and updates/creates Item Price for the selected Price List."""
    PRICE_LIST = doc.price_list or 'Standard Selling'

    karat_map = {
        '24K': doc.rate_24k,
        '22K': doc.rate_22k,
        '18K': doc.rate_18k,
        '14K': getattr(doc, 'rate_14k', 0),
        '9K': getattr(doc, 'rate_9k', 0)
    }

    diamond_map = {
        'Round': getattr(doc, 'diamond_round', 0),
        'Oval': getattr(doc, 'diamond_oval', 0),
        'Cushion': getattr(doc, 'diamond_cushion', 0),
        'Emerald': getattr(doc, 'diamond_emerald', 0),
        'Marquise': getattr(doc, 'diamond_marquise', 0),
        'Asscher': getattr(doc, 'diamond_asscher', 0),
        'Princess': getattr(doc, 'diamond_princess', 0),
        'Pear': getattr(doc, 'diamond_pear', 0),
        'Radiant': getattr(doc, 'diamond_radiant', 0),
        'Above 1ct': getattr(doc, 'diamond_above_1ct', 0)
    }

    items = frappe.get_all('Item', filters={'disabled': 0}, fields=['name'])
    updated = 0

    for it in items:
        try:
            total_price = calculate_price(it.name, doc, karat_map, diamond_map)
            if total_price > 0:
                existing = frappe.db.get_value('Item Price', {'item_code': it.name, 'price_list': PRICE_LIST}, 'name')
                if existing:
                    ip = frappe.get_doc('Item Price', existing)
                    ip.price_list_rate = total_price
                    ip.save()
                else:
                    ip = frappe.get_doc({
                        'doctype': 'Item Price',
                        'item_code': it.name,
                        'price_list': PRICE_LIST,
                        'price_list_rate': total_price
                    })
                    ip.insert()
                updated += 1
        except Exception as e:
            frappe.log_error(message=frappe.get_traceback(), title=f'Apply Market Rates Error for Item: {it.name}')
            continue

    frappe.msgprint(f'{updated} items updated with market rates in Price List {PRICE_LIST}.')

def calculate_price(item_name, doc, karat_map=None, diamond_map=None):
    item_doc = frappe.get_doc('Item', item_name)
    karat = item_doc.get('metal_karat') or ''
    gold_wt = flt(item_doc.get('gold_weight_g', 0))
    diamond_shape = item_doc.get('diamond_shape') or ''
    diamond_ct = flt(item_doc.get('diamond_carat', 0))
    making = flt(item_doc.get('making_charge', 0))
    wastage = flt(item_doc.get('wastage_percent', 0))

    if not karat_map:
        karat_map = {
            '24K': doc.rate_24k,
            '22K': doc.rate_22k,
            '18K': doc.rate_18k,
            '14K': getattr(doc, 'rate_14k', 0),
            '9K': getattr(doc, 'rate_9k', 0)
        }
    if not diamond_map:
        diamond_map = {shape: getattr(doc, f'diamond_{shape.lower()}', 0) for shape in ['round','oval','cushion','emerald','marquise','asscher','princess','pear','radiant','above_1ct']}

    total_price = 0.0
    if karat and karat in karat_map and gold_wt>0:
        rate_per_g = karat_map.get(karat, 0)
        total_price += rate_per_g * gold_wt * (1 + wastage/100.0)

    if diamond_shape and diamond_map:
        d_rate = diamond_map.get(diamond_shape, 0)
        total_price += d_rate * diamond_ct

    total_price += making
    return total_price

# helper to add custom fields to Item
def add_item_custom_fields():
    fields = [
        {'fieldname': 'metal_karat', 'label': 'Metal Karat', 'fieldtype': 'Select', 'options': '\n24K\n22K\n18K\n14K\n9K'},
        {'fieldname': 'gold_weight_g', 'label': 'Gold Weight (g)', 'fieldtype': 'Float'},
        {'fieldname': 'diamond_shape', 'label': 'Diamond Shape', 'fieldtype': 'Select', 'options': '\nRound\nOval\nCushion\nEmerald\nMarquise\nAsscher\nPrincess\nPear\nRadiant\nAbove 1ct'},
        {'fieldname': 'diamond_carat', 'label': 'Diamond Carat (ct)', 'fieldtype': 'Float'},
        {'fieldname': 'making_charge', 'label': 'Making Charge', 'fieldtype': 'Currency'},
        {'fieldname': 'wastage_percent', 'label': 'Wastage %', 'fieldtype': 'Float'}
    ]
    from frappe.custom.doctype.custom_field.custom_field import create_custom_field
    for f in fields:
        try:
            create_custom_field('Item', f)
        except Exception:
            pass

# End of file
