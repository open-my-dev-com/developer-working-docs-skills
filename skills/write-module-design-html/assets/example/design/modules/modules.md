# Online shop: module design

The design of a module that handles order cancellation and refunds in the order service, and a module that manages the shopping cart in the buyer app.

## Common rules

| Name | Description |
|---|---|
| Time | The type `time` is a UTC time in seconds. A time received as input and a time read from the clock lose the part below one second as soon as they are received. A time read from storage is used as it is. |
| Current time | The current time is read only where the processing order says to read it from the system clock. Everywhere else, the time received as input is used. |
| String length | The number of characters is counted in Unicode code points. Leading and trailing whitespace means Unicode whitespace characters. |
| Integer | The type `integer` is a 64-bit signed integer. A boolean and a decimal fraction are not integers. |
| No value | In an expression, `none` means there is no value. For a string, a missing key and an empty string are both treated as none. |
| Passing errors | An error of a function is passed to the caller with the physical name of the error and the extra values written in the error table. The means of passing (exception or result value) follows the convention of the implementation language. |
| Rules the caller guarantees | The module does not check again a value that the input description says the caller guarantees. The behavior when a value that breaks the rule arrives is not defined. |
| Passing exceptions | In the exception handling of the common items, passing to the caller means passing that failure on unchanged. |
| Log | A log is written only where the processing order or the exception handling says to write one. It is one line at error level and holds the module ID, the physical name of the function, and the cause (the kind and message of the failure). One failure may be recorded in several modules. |

## Modules

| Module | Component | Responsibility | Operations | Status |
|---|---|---|---|---|
| [Cart (MOD-CRT-001)](md/MOD-CRT-001.md) | Buyer app (device) | Manages one cart inside the buyer app. It takes the operations of adding items, changing quantities, and applying a coupon, reflects them in the cart, and has the content saved on the device so that it stays after the app is closed and opened again. | Restore the saved cart, Add a product, Change the quantity, Apply or remove the coupon, Lock the cart, Release the lock, Empty the cart, Save the changes, Save before ending | Confirmed |
| [Cart amount calculation (MOD-CRT-002)](md/MOD-CRT-002.md) | Buyer app (device) | Calculates the item subtotal, the discount, the amount to pay, and the tax included, from the cart lines and the coupon. It is a calculation that remembers nothing, so the same input always gives the same result. | Calculate the amounts | Confirmed |
| [Cart storage (MOD-CRT-003)](md/MOD-CRT-003.md) | Buyer app (device) | Saves the whole cart into one file on the device and reads it back from the saved file. A file that cannot be read or that breaks the rules is not repaired. It is set aside, and an empty cart is given. | Save the cart, Read the saved cart | Confirmed |
| [Order cancellation (MOD-ORD-001)](md/MOD-ORD-001.md) | Order service (server) | Changes one order with a cancel request to the cancelled state, creates the refund record for that order, and sends out the refund request. Judging whether the order can be cancelled is left to the cancel-check module, and talking to the provider is left to the refund request module. | Cancel the order | Confirmed |
| [Cancel check (MOD-ORD-002)](md/MOD-ORD-002.md) | Order service (server) | Answers whether an order can still be cancelled, from the order status and the payment time. It is a calculation that uses neither storage nor a clock, so the rules can be tested on their own. | Judge whether the order can be cancelled | Confirmed |
| [Refund request (MOD-PAY-001)](md/MOD-PAY-001.md) | Order service (server) | Asks the provider for one refund and records the result in the refund record. A refund that failed, or whose request could not be sent, is requested again at regular intervals. After it has failed the set number of times, it is left in the given-up state. | Request one refund, Request unfinished refunds again | Confirmed |

## By requirement

| Requirement | Module |
|---|---|
| Cart amount calculation (REQ-CRT-001) | Cart (MOD-CRT-001); Cart (MOD-CRT-001): Add a product; Cart (MOD-CRT-001): Apply or remove the coupon; Cart (MOD-CRT-001): Change the quantity; Cart amount calculation (MOD-CRT-002); Cart amount calculation (MOD-CRT-002): Calculate the amounts |
| Cart persistence (REQ-CRT-002) | Cart (MOD-CRT-001); Cart (MOD-CRT-001): Restore the saved cart; Cart (MOD-CRT-001): Save before ending; Cart (MOD-CRT-001): Save the changes; Cart storage (MOD-CRT-003); Cart storage (MOD-CRT-003): Read the saved cart; Cart storage (MOD-CRT-003): Save the cart |
| Order cancellation (REQ-ORD-002) | Cancel check (MOD-ORD-002); Cancel check (MOD-ORD-002): Judge whether the order can be cancelled; Order cancellation (MOD-ORD-001); Order cancellation (MOD-ORD-001): Cancel the order; Refund request (MOD-PAY-001) |

## History

| Date | Change | Based on | By |
|---|---|---|---|
| 2026-12-18 | First version: order cancellation, shopping cart. | Order cancellation REQ-ORD-002 | Kim |
