# Cart storage (MOD-CRT-003)

- Status: Confirmed
- Component: Buyer app (device)
- Basis: Cart persistence (REQ-CRT-002)

## History

| Date | Change | By |
|---|---|---|
| 2026-12-18 | First version. | Kim |

## 1 Overview

Saves the whole cart into one file on the device and reads it back from the saved file. A file that cannot be read or that breaks the rules is not repaired. It is set aside, and an empty cart is given.

| Relation | With | What for |
|---|---|---|
| Caller | Cart (MOD-CRT-001) | Save the cart, Read the saved cart |
| External interface | File write (`file_write`) | Replaces the whole `FILE_NAME` file in the storage folder. It writes everything to `FILE_NAME` + `.tmp` in the same folder, asks for the data to reach the storage device (fsync), closes it, and renames it over `FILE_NAME`. The previous file stays intact even if the power goes off during the write. |
| External interface | File read (`file_read`) | Reads the whole `FILE_NAME` file in the storage folder. |
| External interface | File set aside (`file_set_aside`) | Renames the `FILE_NAME` file to `FILE_NAME` + `.bad`. If the same name already exists, it is overwritten. The file is kept so that the cause can be investigated. |

## 2 Operations

| # | Operation | Physical name | Trigger | What it does |
|---|---|---|---|---|
| 4.1 | Save the cart | `save` | On call | Writes the cart to the file |
| 4.2 | Read the saved cart | `load` | On call | Reads the cart from the file |

## 3 Module variables

The module keeps no variable between two calls.

## 4 Operations in detail

### 4.1 Save the cart `save`

Writes the cart passed by the cart module to the file.

- Trigger: On call
- Caller: Cart (MOD-CRT-001): Save the changes; Cart (MOD-CRT-001): Save before ending
- Basis: Cart persistence (REQ-CRT-002)

#### Inputs, outputs and names

| Kind | Logical name | Physical name | Type | Description |
|---|---|---|---|---|
| Input | Cart | `cart` | `Cart` | The caller guarantees that it follows the rules of Cart. |
| Input | Saved time | `now` | `time` | The current time read by the caller. |
| Local | Stored file content | `stored` | `StoredCart` | The content to write to the file. |
| Local | File content | `content` | `bytes` | `stored` converted to JSON. |
| Constant | File format version | `FORMAT_VERSION` |  | 1. The format version of the stored file. |

#### Processing steps

- **1** Builds the content to save. The state of the cart is not put in.
    - `stored = StoredCart(version = FORMAT_VERSION, saved_at = now, lines = cart.lines, coupon = cart.coupon)`
- **2** Converts it to JSON.
    - `content = UTF-8 JSON(stored)`
- **3** Writes it to the file.
    - External request: `file_write  [File write]`
    - Sent: `content`
    - Outcome written: `Ends → Ends normally`
    - Outcome failed: `Stops → Error: Save failed`

#### Errors

| Error | Physical name | When | Result for the caller |
|---|---|---|---|
| Save failed | `not_saved` | The file could not be written. | The file saved before stays as it was. |

### 4.2 Read the saved cart `load`

The cart module calls it when the app starts, to get the previous cart. It never ends with an error, and if there is nothing to read, it gives an empty cart.

- Trigger: On call
- Caller: Cart (MOD-CRT-001): Restore the saved cart
- Basis: Cart persistence (REQ-CRT-002)

#### Inputs, outputs and names

| Kind | Logical name | Physical name | Type | Description |
|---|---|---|---|---|
| Output | Cart | `cart` | `Cart` | The cart that was saved. An empty cart if there is none or it cannot be read. |
| Local | File content | `content` | `bytes` | The file content that was read. |
| Local | Stored file content | `stored` | `StoredCart` | `content` after parsing. |
| Local | Empty cart | `empty_cart` | `Cart` | A cart whose line list is empty, which has no coupon, and whose state is `EMPTY`. |

#### Processing steps

- **1** Reads the file. If the file is missing or cannot be read, returns an empty cart.
    - External request: `file_read  [File read]`
    - Outcome read: `content = the content read. Goes to the next step`
    - Outcome missing: `cart = empty_cart → Ends normally`
    - Outcome unreadable: `Writes a log. cart = empty_cart. Does not touch the file → Ends normally`
- **2** Parses the content as JSON and checks that it meets all the rules of StoredCart in section 5.1.
    - `stored = parse(content). Checks all the reading rules of section 5.1 and the rule of each field`
- **3** If anything breaks the rules, sets the file aside and returns an empty cart. It does not pick out and use only the parts that are correct.
    - Condition: `parse failure or rule violation`
    - **3.1** Sets the file aside.
        - External request: `file_set_aside  [File set aside]`
        - Outcome done: `Goes to the next step`
        - Outcome failed: `Writes a log. Goes to the next step`
    - **3.2** Returns an empty cart. **[Ends normally]**
        - `cart = empty_cart`
- **4** Builds the cart from the content that was read and returns it. The state is open if there are lines, and empty if there are none. **[Ends normally]**
    - `cart = Cart(lines = stored.lines, coupon = stored.coupon, state = (line count > 0) ? OPEN : EMPTY)`

#### Notes

- Even if the cart was locked when it was saved, it comes back in the open state when read, because the state is not stored.
- The minimum order amount of the coupon is not checked here.

## 5 Reference

### 5.1 Data structures

#### Stored file content `StoredCart`

The content stored in the file. It is one UTF-8 JSON object, and the key names are the same as the physical names.

| Logical name | Physical name | Type | Required | Rule |
|---|---|---|---|---|
| File format version | `version` | `integer` | Yes | Always `FORMAT_VERSION`. |
| Saved time | `saved_at` | `text` | No | UTC, in the form `2026-12-18T01:02:03Z`. It lets a person looking at the file see when it was saved. It is always put in when writing. It is not used or checked when reading. |
| Line list | `lines` | `list<CartLine>` | Yes | A JSON array, in the order the items were added. Each element is an object with the keys `product_id`, `unit_price`, `quantity`. It follows all the rules of Cart and CartLine in section 5.1 of the design of the cart (MOD-CRT-001). |
| Coupon | `coupon` | `Coupon` | No | JSON `null` if there is none. If there is one, an object with the keys `code`, `kind`, `value`, `min_subtotal`, and it follows the rules of Coupon in section 5.1 of the design of the cart (MOD-CRT-001). |

- When writing: the order of keys and the whitespace are not defined. Characters that are not ASCII are not escaped and are written in UTF-8.
- When reading: if the file cannot be read as UTF-8 or the standard JSON parse fails, it is a violation. A BOM at the start of the file, other content after the end, `NaN` and `Infinity` are also parse failures.
- When reading: if the top level is not a JSON object, it is a violation.
- When reading: if the same key appears twice, the later one is used.
- When reading: keys that are not listed here are ignored wherever they are.
- When reading: if a boolean, a decimal fraction (including `1.0` and `1e2`), a string, or a number beyond the 64-bit range appears where an integer is expected, it is a violation.
- When reading: if a required key is missing, it is a violation. `coupon` may have no key, and in that case there is no coupon.

#### Cart `Cart`

One cart. The state of the cart is not stored.

Defined in: Section 5.1 of the design of the cart (MOD-CRT-001)

### 5.2 Constants

| Logical name | Physical name | Value | Description |
|---|---|---|---|
| File format version | `FORMAT_VERSION` | 1 | The format version of the stored file. |
| File name | `FILE_NAME` | cart.json | The file name inside the storage folder. |

### 5.3 External interfaces

#### File write `file_write`

Replaces the whole `FILE_NAME` file in the storage folder. It writes everything to `FILE_NAME` + `.tmp` in the same folder, asks for the data to reach the storage device (fsync), closes it, and renames it over `FILE_NAME`. The previous file stays intact even if the power goes off during the write.

Sent

| Logical name | Physical name | Type | Description |
|---|---|---|---|
| File content | `content` | `bytes` | StoredCart converted to UTF-8 JSON. |

| Outcome | Physical name | When |
|---|---|---|
| Write succeeded | `written` | Everything up to the rename succeeded. |
| Write failed | `failed` | Any of the write, close, or rename failed (no space, no permission, no storage folder, and so on). The remaining `.tmp` file is deleted. If it cannot be deleted, the result is the same and no log is written. |

- If the `.tmp` file already exists, it is overwritten.
- If the storage folder does not exist, it is not created.

#### File read `file_read`

Reads the whole `FILE_NAME` file in the storage folder.

Received

| Logical name | Physical name | Type | Description |
|---|---|---|---|
| File content | `content` | `bytes` | The entire file content. |

| Outcome | Physical name | When |
|---|---|---|
| Read succeeded | `read` | The file exists and was read to the end. |
| File missing | `missing` | There is nothing at that path. This includes the case where the storage folder does not exist. |
| Read failed | `unreadable` | Every other read failure. There is no permission, what is at that path is a folder, and so on. |

#### File set aside `file_set_aside`

Renames the `FILE_NAME` file to `FILE_NAME` + `.bad`. If the same name already exists, it is overwritten. The file is kept so that the cause can be investigated.

| Outcome | Physical name | When |
|---|---|---|
| Set aside | `done` | The file was renamed. |
| Set aside failed | `failed` | The file could not be renamed. |

## 6 Common to all operations

### 6.1 Assumptions and constraints

- Save and read do not return until the call is finished (synchronous execution).
- Save and read do not run at the same time. The caller (the cart module) calls them one at a time.
- The three items in section 5.3 are procedures implemented inside this module. The only things outside the module are the file functions of the operating system that those procedures use (open, write, fsync, close, rename, delete).
- The path of the storage folder is given to this module when the program starts.

### 6.2 Exception handling

- Every failure of a file operation becomes one of the result types in section 5.3, so there is nothing to handle separately.
- If the JSON conversion in step 2 of save (4.1) fails, it is a defect of the program, so a log is written and the failure is passed to the caller.
