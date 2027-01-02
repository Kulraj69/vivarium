CREATE TABLE bookmarks (
  owner TEXT NOT NULL,
  view TEXT NOT NULL,
  label TEXT NOT NULL,
  updated TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY(owner,view)
);
--> statement-breakpoint
CREATE TABLE totals (
  day TEXT NOT NULL,
  surface TEXT NOT NULL,
  event TEXT NOT NULL,
  n INTEGER NOT NULL DEFAULT 1,
  PRIMARY KEY(day,surface,event)
);
