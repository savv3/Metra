# Notice board plugin

A notice board for the users of a Metra installation, such as the board:

- posts with a title and text, and replies below each post;
- the board ordered by the latest activity, with pinned posts first;
- each user chooses whether they get new posts, or new posts and replies,
  by email (in their language, never about their own posts), and new posts
  show under the bell;
- authors edit and delete their own posts and replies; admins can edit,
  pin and delete any.

Official and bundled, but it starts turned off: an admin turns it on under
Settings > Add-ons (an installation that lists it in `METRA_PLUGINS` has it
on from the start). Admin can do everything,
Board and Treasurer write, Read-only reads. Members (personal links) do not
see the board.

Personal data: posts and replies name their author (a user, not a member),
and each user's email choice and its language. When a user is removed their
posts stay, shown as by a removed user.

The guide for users is in `src/metra_noticeboard/help/` (Swedish, English
and Finnish), shown in the app's help pages.
