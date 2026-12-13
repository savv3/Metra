# Getting started

Metra keeps your register of households or other units and the people you
contact, collects readings, sends messages and newsletters, and makes
invoices.

## The menu

The menu is on the left, in sections: **Register**, **Finance**,
**Communication**, and **Add-ons** for add-ons that do not belong in one of
the others. Turned-on add-ons such as Bookkeeping and Meetings show in their
section. **Settings** and **Help** are at the bottom. On a phone, open the
menu with the button at the top left.

- **Units** and **People**: the register. With a single unit type, the menu uses that type's own name (for example **Cabins**).
- **Readings**: reading rounds, such as the yearly water meter reading.
- **Invoices**: invoice runs, payments and reminders.
- **Send-outs**: messages, urgent alerts and newsletters, with their delivery status.
- **Settings**: the organisation, the register's unit types and fields, reading types, invoice settings and fee plans, message templates, users and roles, integrations and backups. See "Settings" below.
- **Help**: these guides. Every page's Help link opens the guide for that page.

Your own language, the light or dark theme and two-factor login are in the
menu under your name.

The **bell** next to your name shows how many notifications you have not
read, such as a failed backup or changes members sent in. See
[Notifications](/help/notifications/).

## Setting up a new installation

The first admin to log in is taken through the **setup wizard**, one page at
a time:

1. **Organisation**: name, business ID, address and the public contact details.
2. **Language**: your own language. Everyone picks their own.
3. **Logo**: shown on the public page, members' pages, letters and invoices.
4. **Units and fields**: unit types and their fields. **Add the water association example** gives you households with property ID, meter number and other fields, and a yearly water meter.
5. **Email and SMS**: how email is sent (also under **Settings > Email**), what is set up for SMS, and a test message to you.
6. **Invoices**: bank account, payment terms, VAT and numbering.
7. **Invite the board**: each person gets an email with a link to choose a password.

Any step can be skipped, and nothing changes until a step is saved. Admins
can run the wizard again under **Settings > Setup wizard**.

## Settings

**Settings** in the menu collects everything an admin sets up, grouped by
task:

- **Organisation**: name, business ID, contact details, logo and the public page.
- **Register**: unit types and their fields, fields for people, and tags.
- **Readings**: reading types.
- **Invoicing**: invoice settings and fee plans. A fee plan's fee lines are edited in the plan itself.
- **Messages**: how email is sent, message templates, notices on the public page, and newsletter consents.
- **Users and roles**: who can log in, and what each role may do.
- **Integrations**: API clients, webhooks and other connections, when they are turned on.
- **Backups** and the **Setup wizard**.

Everyone sees only what their role may change, and the menu shows Settings
only to those who can change something there.

A short note beside some links says what still needs doing, such as a
missing bank account or from address, and when the last backup was taken.
Some settings open in an older-looking page with a blue header; **Back to
Metra settings** at its top right, or saving, brings you back.

## Members

Members never log in. They get a personal link by SMS, email or letter, where
they report their reading and correct their contact details. See
[Readings](/help/readings/).

## Add-ons

Add-ons add features, such as SMS through 46elks or meeting minutes. An admin
sees the add-ons installed on the server under **Settings > Add-ons** and
turns each one on or off with its switch. Before turning one off, Metra says
what will change, for example that email is sent through it now. An add-on
that is off disappears from the menu and pages at once, and its data is kept for when
it is turned on again. Add-ons with settings, such as an API key, or with
setting pages of their own, such as the meetings add-on's agenda templates,
have a **Settings** link there, and add-ons with pages of their own an
**Open** link. Pages of their own are also listed on the
Settings page, in the section they belong to. A saved password or key is never shown again: leave
the field empty to keep it, or enter a new one. A setting that is greyed out is
set on the server and cannot be changed in the app. Installing a new add-on is
done on the server; see the installation guide.

To send SMS, open the **46elks SMS** add-on's **Settings**, enter the API
username and password from your 46elks account and the sender shown on the
phone (up to 11 letters and digits), and send a test SMS from the same
page or the setup wizard. **Test mode** lets 46elks check messages without sending them.
