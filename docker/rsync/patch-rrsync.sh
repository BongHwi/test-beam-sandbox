#!/bin/sh
# SPDX-License-Identifier: LGPL-3.0-or-later
# Changes to the rrsync of rsync 3.1.3 (a perl script) for the read-only endpoint; each change is checked.
# - accept --dirs, which the macOS openrsync client sends (rrsync already accepts its short form -d);
# - refuse --files-from, whose list from the client is not checked for paths outside the directory;
# - check every path after glob expansion, expand no braces and refuse wildcards that matched nothing, so {/etc,x},
#   .{.} or .[.] cannot leave the directory.
set -eu
f=${1:-/usr/share/rsync/scripts/rrsync}
grep -q "^  'no-implied-dirs' => 0,\$" "$f"
grep -q "^  'files-from' => 3,\$" "$f"
grep -q '^    push(@args, bsd_glob($_, GLOB_LIMIT|GLOB_NOCHECK|GLOB_BRACE|GLOB_QUOTE));$' "$f"
sed -i "s/^  'no-implied-dirs' => 0,\$/  'dirs' => 0,\n  'no-implied-dirs' => 0,/" "$f"
sed -i "s/^  'files-from' => 3,\$/  'files-from' => -1,/" "$f"
sed -i 's/^    push(@args, bsd_glob($_, GLOB_LIMIT|GLOB_NOCHECK|GLOB_BRACE|GLOB_QUOTE));$/    foreach my $path (bsd_glob($_, GLOB_LIMIT|GLOB_NOCHECK|GLOB_QUOTE)) {\n      die "$0: do not use .., an absolute path or an unmatched wildcard!\\n" if $subdir ne "\/" \&\& ($path =~ m{(^|\/)\\.\\.(\/|$)} || $path =~ m{^\/} || $path =~ m{[][*?{}]});\n      push(@args, $path);\n    }/' "$f"
grep -q "^  'dirs' => 0,\$" "$f"
grep -q "^  'files-from' => -1,\$" "$f"
grep -q 'foreach my $path (bsd_glob($_, GLOB_LIMIT|GLOB_NOCHECK|GLOB_QUOTE))' "$f"
perl -c "$f"
