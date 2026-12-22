# Cart (MOD-CRT-001)

- Status: Confirmed
- Component: Buyer app (device)
- Basis: Cart amount calculation (REQ-CRT-001), Cart persistence (REQ-CRT-002)

## History

| Date | Change | By |
|---|---|---|
| 2026-12-18 | First version. | Kim |

## 1 Overview

Manages one cart inside the buyer app. It takes the operations of adding items, changing quantities, and applying a coupon, reflects them in the cart, and has the content saved on the device so that it stays after the app is closed and opened again.

| Relation | With | What for |
|---|---|---|
| Caller | SCR-CRT-001 | Add a product, Change the quantity, Apply or remove the coupon, Lock the cart, Release the lock, Empty the cart |
| Called module | Cart amount calculation (MOD-CRT-002) | Passes the lines and the coupon and receives the amounts. |
| Called module | Cart storage (MOD-CRT-003) | Saves the cart to the file and reads it back. |

## 2 Operations

| # | Operation | Physical name | Trigger | What it does |
|---|---|---|---|---|
| 4.1 | Restore the saved cart | `restore` | At program start | Reads the cart from the saved file |
| 4.2 | Add a product | `add_line` | On call | Adds a product, or adds to the quantity of one already there |
| 4.3 | Change the quantity | `set_quantity` | On call | Changes the quantity of a line, or removes the line |
| 4.4 | Apply or remove the coupon | `set_coupon` | On call | Applies one coupon, or removes it |
| 4.5 | Lock the cart | `lock` | On call | Locks the content and returns the amounts |
| 4.6 | Release the lock | `unlock` | On call | Unlocks so the content can be changed again |
| 4.7 | Empty the cart | `clear` | On call | Removes all lines and the coupon |
| 4.8 | Save the changes | `autosave` | At an interval | Saves to the file when something changed |
| 4.9 | Save before ending | `flush` | At program stop | Saves the remaining changes to the file |

## 3 Module variables

| Logical name | Physical name | Type | Description |
|---|---|---|---|
| Cart | `cart` | `Cart` | The current cart. Every function reads and changes this value, not the file. Its structure is in section 5.1. |
| Save-needed flag | `dirty` | `boolean` | A flag showing whether there is a change to save to the file. The functions that change the cart content (4.2 to 4.4, 4.7) set it to true. The autosave (4.8) and the save on exit (4.9) write to the file only when it is true, and then set it to false. At first it is false. |

## 4 Operations in detail

### 4.1 Restore the saved cart `restore`

Makes the app start with the cart that was put together last time.

- Trigger: At program start
- Basis: Cart persistence (REQ-CRT-002)

#### Inputs, outputs and names

| Kind | Logical name | Physical name | Type | Description |
|---|---|---|---|---|
| Module variable | Cart | `cart` | `Cart` | The current cart. Every function reads and changes this value, not the file. Its structure is in section 5.1. |
| Constant | Autosave interval | `AUTOSAVE_SECONDS` |  | 5 seconds. The run interval of the autosave (4.8). |

#### Processing steps

- **1** Reads the saved cart and makes it the current cart.
    - Calls: `MOD-CRT-003.load()  [Cart storage (MOD-CRT-003): Read the saved cart]`
    - Use of the result: `cart = the returned cart`
- **2** Starts the autosave. **[Ends normally]**
    - `start the autosave timer with an interval of AUTOSAVE_SECONDS seconds`

#### Notes

- The read (`load`) never ends with an error. If nothing is saved or it cannot be read, it gives an empty cart.

### 4.2 Add a product `add_line`

Called when the buyer chooses a quantity on the product screen and adds the product. If the product is already in the cart, the quantity is added.

- Trigger: On call
- Caller: SCR-CRT-001
- Basis: Cart amount calculation (REQ-CRT-001)

#### Inputs, outputs and names

| Kind | Logical name | Physical name | Type | Description |
|---|---|---|---|---|
| Input | Product ID | `product_id` | `text` | The product to add. The caller guarantees that it follows the rules of CartLine. |
| Input | Unit price | `unit_price` | `integer` | Tax included, in won. The caller guarantees that it follows the rules of CartLine. |
| Input | Quantity to add | `add_quantity` | `integer` | The quantity to add this time. This function checks the range. |
| Output | Amounts | `totals` | `Totals` | The amounts after the change. |
| Local | Line found | `line` | `CartLine` | The line in the cart with the same product ID. May be absent. |
| Module variable | Cart | `cart` | `Cart` | The current cart. Every function reads and changes this value, not the file. Its structure is in section 5.1. |
| Module variable | Save-needed flag | `dirty` | `boolean` | A flag showing whether there is a change to save to the file. The functions that change the cart content (4.2 to 4.4, 4.7) set it to true. The autosave (4.8) and the save on exit (4.9) write to the file only when it is true, and then set it to false. At first it is false. |
| Constant | Most lines | `MAX_LINES` |  | 50 lines. The number of different products that can be put in the cart. |
| Constant | Most quantity per line | `MAX_QUANTITY` |  | 99 items. The largest quantity of one line. |
| State value | Open | `OPEN` |  | There are lines and the content can be changed. |
| State value | Locked | `LOCKED` |  | The content cannot be changed. |

#### Processing steps

- **1** Checks whether the cart is locked. Stops when it is. **[Error: Locked]**
    - Condition: `cart.state == LOCKED`
- **2** Checks that the quantity to add is within the range. Stops when it is outside. **[Error: Quantity out of range]**
    - Condition: `add_quantity < 1 or add_quantity > MAX_QUANTITY`
- **3** Finds the line of the same product.
    - `line = the line of cart.lines with line.product_id == product_id. none if absent`
- **4** If the line exists, adds to that line.
    - Condition: `line != none`
    - **4.1** Checks whether the added quantity is over the limit. Stops when it is. **[Error: Quantity out of range]**
        - Condition: `line.quantity + add_quantity > MAX_QUANTITY`
    - **4.2** Adds the quantity and sets the unit price to the new value. The order of the lines is not changed.
        - `line.quantity = line.quantity + add_quantity`<br>`line.unit_price = unit_price`
- **5** If the line does not exist, makes a new line.
    - Condition: `line == none`
    - **5.1** Checks whether the number of lines has reached the limit. Stops when it has. **[Error: Too many lines]**
        - Condition: `number of lines in cart.lines == MAX_LINES`
    - **5.2** Appends the new line at the end.
        - `add CartLine(product_id, unit_price, quantity = add_quantity) to cart.lines`
- **6** Sets the cart state to open and turns on the save-needed flag.
    - `cart.state = OPEN`<br>`dirty = true`
- **7** Calculates the amounts and returns them. **[Ends normally]**
    - Calls: `MOD-CRT-002.totals(lines = cart.lines, coupon = cart.coupon)  [Cart amount calculation (MOD-CRT-002): Calculate the amounts]`
    - Use of the result: `totals = the returned totals`

#### Errors

| Error | Physical name | When | Result for the caller |
|---|---|---|---|
| Locked | `locked` | The cart is locked. | Nothing changes. |
| Quantity out of range | `bad_quantity` | The quantity to add is less than 1 or more than the most quantity per line. Or the quantity added to an existing line is more than the most quantity per line. | Nothing changes. |
| Too many lines | `too_many_lines` | A new line is needed but the number of lines is already the most lines. | Nothing changes. |

### 4.3 Change the quantity `set_quantity`

Called when the buyer changes or removes the quantity of one line on the cart screen. A quantity of 0 means removing the line.

- Trigger: On call
- Caller: SCR-CRT-001
- Basis: Cart amount calculation (REQ-CRT-001)

#### Inputs, outputs and names

| Kind | Logical name | Physical name | Type | Description |
|---|---|---|---|---|
| Input | Product ID | `product_id` | `text` | The product of the line to change. |
| Input | New quantity | `new_quantity` | `integer` | If 0, the line is removed. This function checks the range. |
| Output | Amounts | `totals` | `Totals` | The amounts after the change. |
| Local | Line found | `line` | `CartLine` | The line in the cart with the same product ID. May be absent. |
| Module variable | Cart | `cart` | `Cart` | The current cart. Every function reads and changes this value, not the file. Its structure is in section 5.1. |
| Module variable | Save-needed flag | `dirty` | `boolean` | A flag showing whether there is a change to save to the file. The functions that change the cart content (4.2 to 4.4, 4.7) set it to true. The autosave (4.8) and the save on exit (4.9) write to the file only when it is true, and then set it to false. At first it is false. |
| Constant | Most quantity per line | `MAX_QUANTITY` |  | 99 items. The largest quantity of one line. |
| State value | Empty | `EMPTY` |  | There are no lines. |
| State value | Locked | `LOCKED` |  | The content cannot be changed. |

#### Processing steps

- **1** Checks whether the cart is locked. Stops when it is. **[Error: Locked]**
    - Condition: `cart.state == LOCKED`
- **2** Checks that the new quantity is within the range. Stops when it is outside. **[Error: Quantity out of range]**
    - Condition: `new_quantity < 0 or new_quantity > MAX_QUANTITY`
- **3** Finds the line of the same product.
    - `line = the line of cart.lines with line.product_id == product_id. none if absent`
- **4** Checks whether the line was found. Stops when it was not. **[Error: No such line]**
    - Condition: `line == none`
- **5** If the new quantity is 0, removes the line.
    - Condition: `new_quantity == 0`
    - **5.1** Removes the line. The order of the remaining lines stays as it is.
        - `remove line from cart.lines`
    - **5.2** If no line is left, sets the cart state to empty.
        - Condition: `number of lines in cart.lines == 0`
        - `cart.state = EMPTY`
- **6** If the new quantity is 1 or more, changes the quantity of the line.
    - Condition: `new_quantity >= 1`
    - `line.quantity = new_quantity`
- **7** Turns on the save-needed flag. It is turned on even if the new quantity is the same as before.
    - `dirty = true`
- **8** Calculates the amounts and returns them. **[Ends normally]**
    - Calls: `MOD-CRT-002.totals(lines = cart.lines, coupon = cart.coupon)  [Cart amount calculation (MOD-CRT-002): Calculate the amounts]`
    - Use of the result: `totals = the returned totals`

#### Errors

| Error | Physical name | When | Result for the caller |
|---|---|---|---|
| Locked | `locked` | The cart is locked. | Nothing changes. |
| Quantity out of range | `bad_quantity` | The new quantity is less than 0 or more than the most quantity per line. | Nothing changes. |
| No such line | `no_such_line` | The cart has no line for that product. | Nothing changes. |

#### Notes

- Even if a line is removed, the coupon is left as it is.

### 4.4 Apply or remove the coupon `set_coupon`

Called when the buyer chooses a coupon or cancels its use. Only one coupon can be used, so a new coupon replaces the previous one.

- Trigger: On call
- Caller: SCR-CRT-001
- Basis: Cart amount calculation (REQ-CRT-001)

#### Inputs, outputs and names

| Kind | Logical name | Physical name | Type | Description |
|---|---|---|---|---|
| Input | Coupon | `coupon` | `Coupon` | (optional) The coupon to apply. If none, the current coupon is removed. The caller guarantees that it follows the rules of Coupon. |
| Output | Amounts | `totals` | `Totals` | The amounts after the change. |
| Local | Item subtotal | `subtotal` | `integer` | The item subtotal before the coupon is applied. |
| Module variable | Cart | `cart` | `Cart` | The current cart. Every function reads and changes this value, not the file. Its structure is in section 5.1. |
| Module variable | Save-needed flag | `dirty` | `boolean` | A flag showing whether there is a change to save to the file. The functions that change the cart content (4.2 to 4.4, 4.7) set it to true. The autosave (4.8) and the save on exit (4.9) write to the file only when it is true, and then set it to false. At first it is false. |
| State value | Locked | `LOCKED` |  | The content cannot be changed. |

#### Processing steps

- **1** Checks whether the cart is locked. Stops when it is. **[Error: Locked]**
    - Condition: `cart.state == LOCKED`
- **2** If there is a coupon, checks the minimum order amount.
    - Condition: `coupon != none`
    - **2.1** Finds the item subtotal without the coupon.
        - Calls: `MOD-CRT-002.totals(lines = cart.lines)  [Cart amount calculation (MOD-CRT-002): Calculate the amounts]`
        - Use of the result: `subtotal = the returned totals.subtotal`
    - **2.2** Checks whether the item subtotal falls short of the minimum order amount. Stops when it does. **[Error: Below the minimum amount]**
        - Condition: `subtotal < coupon.min_subtotal`
- **3** Changes the coupon (removes it if there is none) and turns on the save-needed flag.
    - `cart.coupon = coupon`<br>`dirty = true`
- **4** Calculates the amounts and returns them. **[Ends normally]**
    - Calls: `MOD-CRT-002.totals(lines = cart.lines, coupon = cart.coupon)  [Cart amount calculation (MOD-CRT-002): Calculate the amounts]`
    - Use of the result: `totals = the returned totals`

#### Errors

| Error | Physical name | When | Result for the caller |
|---|---|---|---|
| Locked | `locked` | The cart is locked. | Nothing changes. |
| Below the minimum amount | `below_minimum` | The item subtotal is less than the minimum order amount of the coupon. | `subtotal` and `min_subtotal` (the minimum order amount of the coupon) are attached. Nothing changes, and the previous coupon stays as it was. |

#### Notes

- The minimum order amount is checked only at the moment the coupon is applied. If the quantity is reduced after applying and the subtotal falls, the coupon stays, and only the discount becomes 0 in the amount calculation.
- A coupon can also be applied to an empty cart. The item subtotal is 0 then.

### 4.5 Lock the cart `lock`

Called when moving to the payment screen. Locks the cart so that the content does not change during payment, and returns the amounts at that time.

- Trigger: On call
- Caller: SCR-CRT-001

#### Inputs, outputs and names

| Kind | Logical name | Physical name | Type | Description |
|---|---|---|---|---|
| Output | Amounts | `totals` | `Totals` | The amounts at the time of locking. |
| Module variable | Cart | `cart` | `Cart` | The current cart. Every function reads and changes this value, not the file. Its structure is in section 5.1. |
| State value | Empty | `EMPTY` |  | There are no lines. |
| State value | Open | `OPEN` |  | There are lines and the content can be changed. |
| State value | Locked | `LOCKED` |  | The content cannot be changed. |

#### Processing steps

- **1** Checks whether the cart is empty. Stops when it is. **[Error: Cart is empty]**
    - Condition: `cart.state == EMPTY`
- **2** If the cart is open, changes it to the locked state.
    - Condition: `cart.state == OPEN`
    - `cart.state = LOCKED`
- **3** Calculates the amounts and returns them. **[Ends normally]**
    - Calls: `MOD-CRT-002.totals(lines = cart.lines, coupon = cart.coupon)  [Cart amount calculation (MOD-CRT-002): Calculate the amounts]`
    - Use of the result: `totals = the returned totals`

#### Errors

| Error | Physical name | When | Result for the caller |
|---|---|---|---|
| Cart is empty | `empty` | There is no line at all. | Nothing changes. |

#### Notes

- If the cart is already locked, the state is left as it is and only the amounts are returned.
- The cart state is not stored in the file, so the save-needed flag is not touched.

### 4.6 Release the lock `unlock`

Called when payment is cancelled or fails and the buyer returns to the cart.

- Trigger: On call
- Caller: SCR-CRT-001

#### Inputs, outputs and names

| Kind | Logical name | Physical name | Type | Description |
|---|---|---|---|---|
| Module variable | Cart | `cart` | `Cart` | The current cart. Every function reads and changes this value, not the file. Its structure is in section 5.1. |
| State value | Open | `OPEN` |  | There are lines and the content can be changed. |
| State value | Locked | `LOCKED` |  | The content cannot be changed. |

#### Processing steps

- **1** If the cart is locked, returns it to the open state.
    - Condition: `cart.state == LOCKED`
    - `cart.state = OPEN`

#### Notes

- If the cart is not locked, nothing is done. It is not an error.

### 4.7 Empty the cart `clear`

Called when payment is finished, or when the buyer empties everything. It runs in any state.

- Trigger: On call
- Caller: SCR-CRT-001

#### Inputs, outputs and names

| Kind | Logical name | Physical name | Type | Description |
|---|---|---|---|---|
| Module variable | Cart | `cart` | `Cart` | The current cart. Every function reads and changes this value, not the file. Its structure is in section 5.1. |
| Module variable | Save-needed flag | `dirty` | `boolean` | A flag showing whether there is a change to save to the file. The functions that change the cart content (4.2 to 4.4, 4.7) set it to true. The autosave (4.8) and the save on exit (4.9) write to the file only when it is true, and then set it to false. At first it is false. |
| State value | Empty | `EMPTY` |  | There are no lines. |

#### Processing steps

- **1** Removes all lines and the coupon and sets the cart state to empty.
    - `cart.lines = []`<br>`cart.coupon = none`<br>`cart.state = EMPTY`
- **2** Turns on the save-needed flag. It is turned on even if the cart was already empty. **[Ends normally]**
    - `dirty = true`

### 4.8 Save the changes `autosave`

Saves to the file only when something has changed. It exists so that the file is not written at every operation.

- Trigger: At an interval: Every `AUTOSAVE_SECONDS` seconds, counted from the time the previous run ended.
- Timer starts: Step 2 of the restore (4.1) sets the timer. The first run is `AUTOSAVE_SECONDS` seconds after that.
- Timer stops: Step 1 of the save on exit (4.9) stops the timer.
- If a run fails: Follows section 6.2.
- Basis: Cart persistence (REQ-CRT-002)

#### Inputs, outputs and names

| Kind | Logical name | Physical name | Type | Description |
|---|---|---|---|---|
| Local | Current time | `now` | `time` | Read from the system clock. |
| Module variable | Cart | `cart` | `Cart` | The current cart. Every function reads and changes this value, not the file. Its structure is in section 5.1. |
| Module variable | Save-needed flag | `dirty` | `boolean` | A flag showing whether there is a change to save to the file. The functions that change the cart content (4.2 to 4.4, 4.7) set it to true. The autosave (4.8) and the save on exit (4.9) write to the file only when it is true, and then set it to false. At first it is false. |

#### Processing steps

- **1** Checks whether there is a change to save. Ends when there is none. **[Ends normally]**
    - Condition: `dirty == false`
- **2** Reads the current time.
    - `now = system clock`
- **3** Saves the cart to the file and turns off the save-needed flag. **[Ends normally]**
    - Calls: `MOD-CRT-003.save(cart = cart, now = now)  [Cart storage (MOD-CRT-003): Save the cart]`
    - Use of the result: `dirty = false`
    - On error not_saved: `dirty stays true. The next run saves it again → Ends normally`

#### Notes

- The error `not_saved` is not shown to the buyer and no log is written. Other failures follow section 6.2.

### 4.9 Save before ending `flush`

Saves once just before the program ends normally, so that changes made after the last autosave are not lost.

- Trigger: At program stop
- Basis: Cart persistence (REQ-CRT-002)

#### Inputs, outputs and names

| Kind | Logical name | Physical name | Type | Description |
|---|---|---|---|---|
| Local | Current time | `now` | `time` | Read from the system clock. |
| Module variable | Cart | `cart` | `Cart` | The current cart. Every function reads and changes this value, not the file. Its structure is in section 5.1. |
| Module variable | Save-needed flag | `dirty` | `boolean` | A flag showing whether there is a change to save to the file. The functions that change the cart content (4.2 to 4.4, 4.7) set it to true. The autosave (4.8) and the save on exit (4.9) write to the file only when it is true, and then set it to false. At first it is false. |

#### Processing steps

- **1** Stops the autosave.
    - `stop the autosave timer`
- **2** Checks whether there is a change to save. Ends when there is none. **[Ends normally]**
    - Condition: `dirty == false`
- **3** Reads the current time.
    - `now = system clock`
- **4** Saves the cart to the file and turns off the save-needed flag. **[Ends normally]**
    - Calls: `MOD-CRT-003.save(cart = cart, now = now)  [Cart storage (MOD-CRT-003): Save the cart]`
    - Use of the result: `dirty = false`
    - On error not_saved: `Writes a log. Does not try again → Ends normally`

## 5 Reference

### 5.1 Data structures

#### Cart `Cart`

One cart.

| Logical name | Physical name | Type | Required | Rule |
|---|---|---|---|---|
| Line list | `lines` | `list<CartLine>` | Yes | From 0 to `MAX_LINES` lines. Keeps the order the items were added. The same product ID does not appear twice. |
| Coupon | `coupon` | `Coupon` | No | The coupon applied. Only one. |
| Cart state | `state` | `CartState` | Yes | One of the values in section 5.2. |

#### Cart line `CartLine`

One line of the cart: one product and its quantity.

| Logical name | Physical name | Type | Required | Rule |
|---|---|---|---|---|
| Product ID | `product_id` | `text` | Yes | 1 to 64 characters. Compared as it is, with case distinguished. |
| Unit price | `unit_price` | `integer` | Yes | Tax included, in won. 1 or more and 9,999,999 or less. |
| Quantity | `quantity` | `integer` | Yes | 1 or more and `MAX_QUANTITY` or less. |

#### Coupon `Coupon`

One coupon. The caller decides whether the coupon is valid (period, whether it was used) and passes only a valid coupon.

| Logical name | Physical name | Type | Required | Rule |
|---|---|---|---|---|
| Coupon code | `code` | `text` | Yes | 1 to 32 characters. |
| Discount kind | `kind` | `text` | Yes | `percent` (percentage) or `amount` (fixed amount). |
| Discount value | `value` | `integer` | Yes | For a percentage, 1 or more and 100 or less (%). For a fixed amount, 1 or more (won). |
| Minimum order amount | `min_subtotal` | `integer` | Yes | The smallest item subtotal at which this coupon can be used, in won. 0 or more. |

#### Amounts `Totals`

The result of the amount calculation.

Defined in: Section 5.1 of the design of the cart amount calculation (MOD-CRT-002)

### 5.2 State transitions

#### Cart state

The values of `state` of Cart. Initial state: `EMPTY`

| Logical name | Physical name | Description |
|---|---|---|
| Empty | `EMPTY` | There are no lines. |
| Open | `OPEN` | There are lines and the content can be changed. |
| Locked | `LOCKED` | The content cannot be changed. |

| From | To | When | Operation |
|---|---|---|---|
| Empty | Open | The first product was added. | 4.2 Add a product |
| Empty | Open | The saved cart had lines. | 4.1 Restore the saved cart |
| Open | Empty | The last line was removed. | 4.3 Change the quantity |
| Open | Empty | The cart was emptied. | 4.7 Empty the cart |
| Open | Locked | The cart was locked. | 4.5 Lock the cart |
| Locked | Open | The lock was released. | 4.6 Release the lock |
| Locked | Empty | The cart was emptied. | 4.7 Empty the cart |
| Empty | Empty | A cart that was already empty was emptied. | 4.7 Empty the cart |

### 5.3 Constants

| Logical name | Physical name | Value | Description |
|---|---|---|---|
| Most lines | `MAX_LINES` | 50 lines | The number of different products that can be put in the cart. |
| Most quantity per line | `MAX_QUANTITY` | 99 items | The largest quantity of one line. |
| Autosave interval | `AUTOSAVE_SECONDS` | 5 seconds | The run interval of the autosave (4.8). |

## 6 Common to all operations

### 6.1 Assumptions and constraints

- Functions run one at a time, in the order they arrive. The autosave stands in the same line. Two functions never change the cart at the same time.
- A function does not end until the call to another module returns, and the next function waits meanwhile.
- The restore (4.1) runs only once while the program runs, before any other function. Calls that arrive before it wait, and run in the order they arrived after the restore ends.
- No function is called after the save on exit (4.9). An autosave that was already waiting for its turn when the save on exit stopped the timer is not run.
- The line list being empty and the cart state being empty are always the same.
- The same product ID never appears twice in the line list.
- The coupon stays in the cart even if the lines are gone or the item subtotal falls below the minimum order amount. Making the discount 0 in that case is done by the amount calculation module.

### 6.2 Exception handling

- If a failure outside the processing order occurs in a function called from the screen (4.2 to 4.7), a log is written and that failure is passed to the caller. Changes already made to the cart and the save-needed flag before that are not undone.
- If it occurs in the autosave (4.8), a log is written and only that run ends. The save-needed flag is left as it is, and the next run goes on as usual.
- If it occurs in step 1 of the restore (4.1), a log is written, the cart is left as an empty cart, and step 2 runs as it is.
- If it occurs in the save on exit (4.9), a log is written and it ends.
