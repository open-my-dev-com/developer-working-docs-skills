# Cart amount calculation (MOD-CRT-002)

- Status: Confirmed
- Component: Buyer app (device)
- Basis: Cart amount calculation (REQ-CRT-001)

## History

| Date | Change | By |
|---|---|---|
| 2026-12-18 | First version. | Kim |

## 1 Overview

Calculates the item subtotal, the discount, the amount to pay, and the tax included, from the cart lines and the coupon. It is a calculation that remembers nothing, so the same input always gives the same result.

| Relation | With | What for |
|---|---|---|
| Caller | Cart (MOD-CRT-001) | Calculate the amounts |

## 2 Operations

| # | Operation | Physical name | Trigger | What it does |
|---|---|---|---|---|
| 4.1 | Calculate the amounts | `totals` | On call | Calculates the subtotal, discount, total and tax |

## 3 Module variables

The module keeps no variable between two calls.

## 4 Operations in detail

### 4.1 Calculate the amounts `totals`

The cart module calls it every time the cart changes, to get the four amounts to show on the screen.

- Trigger: On call
- Caller: Cart (MOD-CRT-001): Add a product; Cart (MOD-CRT-001): Change the quantity; Cart (MOD-CRT-001): Apply or remove the coupon; Cart (MOD-CRT-001): Lock the cart
- Basis: Cart amount calculation (REQ-CRT-001)

#### Inputs, outputs and names

| Kind | Logical name | Physical name | Type | Description |
|---|---|---|---|---|
| Input | Line list | `lines` | `list<CartLine>` | 0 or more lines. The caller guarantees that each line follows the rules of CartLine. |
| Input | Coupon | `coupon` | `Coupon` | (optional) May be absent. The caller guarantees that it follows the rules of Coupon. |
| Output | Amounts | `totals` | `Totals` | The four calculated amounts. |
| Local | Item subtotal | `subtotal` | `integer` | The calculation in section 5.3. |
| Local | Discount | `discount` | `integer` | The calculation in section 5.3. |
| Local | Amount to pay | `total` | `integer` | The calculation in section 5.3. |
| Local | Tax included | `tax` | `integer` | The calculation in section 5.3. |

#### Processing steps

- **1** Calculates the item subtotal.
    - `subtotal = item subtotal in section 5.3 (lines)`
- **2** Calculates the discount.
    - `discount = discount in section 5.3 (subtotal, coupon)`
- **3** Calculates the amount to pay.
    - `total = subtotal − discount`
- **4** Calculates the tax included.
    - `tax = tax included in section 5.3 (total)`
- **5** Returns the four amounts. **[Ends normally]**
    - `totals = Totals(subtotal, discount, total, tax)`

#### Notes

- The largest amount (most lines × most quantity per line × the largest unit price of 9,999,999 won) is beyond the range of a 32-bit integer. It is calculated with 64-bit integers.

## 5 Reference

### 5.1 Data structures

#### Amounts `Totals`

The four calculated results.

| Logical name | Physical name | Type | Required | Rule |
|---|---|---|---|---|
| Item subtotal | `subtotal` | `integer` | Yes | In won. 0 or more. |
| Discount | `discount` | `integer` | Yes | In won. 0 or more and at most the item subtotal. |
| Amount to pay | `total` | `integer` | Yes | In won. The item subtotal minus the discount. |
| Tax included | `tax` | `integer` | Yes | In won. The tax contained in the amount to pay. |

#### Cart line `CartLine`

One line of the cart.

Defined in: Section 5.1 of the design of the cart (MOD-CRT-001)

#### Coupon `Coupon`

One coupon.

Defined in: Section 5.1 of the design of the cart (MOD-CRT-001)

### 5.2 Constants

| Logical name | Physical name | Value | Description |
|---|---|---|---|
| Tax rate | `TAX_RATE_PERCENT` | 10 % | Prices include tax. (Cart amount calculation (REQ-CRT-001)) |

### 5.3 Calculations

#### Item subtotal `subtotal`

```
subtotal = Σ (line.unit_price × line.quantity)   (every line of lines)
```

| Logical name | Physical name | Description |
|---|---|---|
| Unit price | `unit_price` | The unit price of the line, in won. |
| Quantity | `quantity` | The quantity of the line. |

| Given | Result |
|---|---|
| no lines | 0 |
| (3,330 won × 3), (1,000 won × 1) | 10,990 |

#### Discount `discount`

```
Use the first row that matches, from the top.
coupon == none                    → discount = 0
subtotal < coupon.min_subtotal    → discount = 0
coupon.kind == "percent"          → discount = floor(subtotal × coupon.value / 100)
coupon.kind == "amount"           → discount = min(coupon.value, subtotal)
```

| Logical name | Physical name | Description |
|---|---|---|
| Discount value | `value` | 1 to 100 (%) for a percentage, 1 or more (won) for a fixed amount. |
| Minimum order amount | `min_subtotal` | The smallest item subtotal at which the coupon can be used, in won. |

Rounding: A percentage discount drops the part below one won.

| Given | Result |
|---|---|
| subtotal = 9,990, percent 15, min_subtotal 0 | floor(149,850 / 100) = 1,498 |
| subtotal = 3,000, amount 5,000, min_subtotal 0 | min(5,000, 3,000) = 3,000 |
| subtotal = 9,999, amount 1,000, min_subtotal 10,000 | 0 (it does not reach the minimum order amount) |
| subtotal = 10,000, amount 1,000, min_subtotal 10,000 | 1,000 (the coupon can be used when it equals the minimum order amount) |

#### Amount to pay `total`

```
total = subtotal − discount
```

| Logical name | Physical name | Description |
|---|---|---|
| Amount to pay | `total` | The discount does not exceed the item subtotal, so it never becomes negative. |

| Given | Result |
|---|---|
| subtotal = 9,990, discount = 1,498 | 8,492 |

#### Tax included `tax`

```
net = floor(total × 100 / (100 + TAX_RATE_PERCENT))
tax = total − net
```

| Logical name | Physical name | Description |
|---|---|---|
| Amount before tax | `net` | The amount with the tax removed, in won. |
| Tax included | `tax` | The tax contained in the amount to pay, in won. |

Rounding: The amount before tax drops the part below one won. As a result, the tax is the rounded-up value.

| Given | Result |
|---|---|
| total = 10,000 | net = floor(1,000,000 / 110) = 9,090, tax = 910 |
| total = 8,492 | net = floor(849,200 / 110) = 7,720, tax = 772 |
| total = 0 | net = 0, tax = 0 |

## 6 Common to all operations

### 6.1 Assumptions and constraints

- All amounts are calculated as integers in won. Decimal calculation (floating point) is not used.
- Multiplication is done first and division last. Division keeps only the quotient (rounds down).

### 6.2 Exception handling

- It reads and writes nothing, so there is no failure outside the processing order.
