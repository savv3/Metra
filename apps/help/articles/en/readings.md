# Readings

A reading round collects one reading per unit, for example everyone's water
meter in October.

## Reading types and rounds

An admin sets up what is read under **Settings > Readings > Reading types**: the unit
type it applies to, the unit of measure (such as m³), the decimals, and
whether it is a meter that keeps counting. Under **Readings**, open a round
(for example "2026") with the dates members may report in.

A round starts as a **draft**: tick **Draft** while you set it up, and nobody
can report to it. Clear the tick to publish it. A published round opens on
its first date and closes after its last date by itself, so there is no
status to remember to change. The list and the round page show where it
stands: *Draft*, *Opens* (a date), *Open until* (a date) or *Closed*. Members
can report, and reminders are sent, only while a published round is open.

## Entering readings

The round page shows how many units have reported and which are missing. Type
values in row by row, or use **Enter** or **Correct** on a unit's page. For a
meter, the usage is the value minus the previous reading. A value lower than
last time, or far above the unit's usual usage, is saved but marked
**Check**. Once a round is closed, its rows show the values with
**Correct** instead of input fields, and the send buttons are gone.
If a reading was entered by mistake, an admin can open it with **Correct**
and choose **More > Remove reading**. A page first shows what happens and
the risks, for example for invoices from the round. The unit then counts as missing a reading in the
round. The removed value still shows under **History** on the same page.
**Export as CSV**, at the top of the round page, downloads the round.

## Start reading and meter change

For reading types with **Cumulative meter**. Use the **Meter change** button
under Readings on the unit's page.

- **When you start using Metra** and the meters are already running: leave
  **Old meter's final reading** empty and enter what the meter shows today as
  **New meter's start reading**. The first round then counts usage from that
  value.
- **When a meter is replaced**: enter the date, the old meter's final reading
  and the new meter's start reading, usually 0. The next usage is what the old
  meter counted since the last reading plus what the new one has counted.

A change counts before the reading of the round that closes on or after its
date. The row shows **Includes a meter change**, and the changes are listed
under **Meter changes** on the unit's page. An admin can remove a change
entered by mistake.

## Members report their own readings

Members never get a password. Each household's contact gets a personal link
to a page, made for phones, where they enter the reading and correct their
own phone, email and address. Their changes are listed under **Readings >
Recent self-service changes**.

On the round page:

- **Send links to all units** sends each unit's main contact a new link on their preferred channel (email or SMS), or the other one if they have no address for it. Those with neither, or who prefer post, are listed for printed letters.
- **Send reminder to units missing a reading** does the same for those who have not reported.
- **Self-service links** prints letters with a QR code for everyone, for those missing a reading, or for those without phone or email.

A link for a round works until the round closes. Making a new link stops the
person's earlier one, and links can be stopped by hand.

The texts are under **Settings > Messages > Message templates**.

## Photo of the meter

An admin chooses, per reading type, under **Photo of the meter** whether
members reporting through their link add a photo: **No photo** (the
default), **Members may add a photo** or **Members must add a photo**. On a
phone the member can take the photo there and then or pick one already
taken. When a photo is required, it is needed for a new reading and whenever
the member changes the value.

Staff can always add, replace or remove a photo when entering or correcting a
reading. A reading with a photo shows a **Photo** link on the round page and
the photo on the reading's page; only signed-in users who may see readings
can open it, and the member sees their own photo on their page.

Photos are made smaller and saved again without location, camera or time
data. They are kept with the data and backups and deleted with the reading.
