ok '~/out.txt has only the standard output' 'report 2>/dev/null | cmp - "$S/out.txt"'
ok '~/err.txt has only the standard error' 'report 2>&1 >/dev/null | cmp - "$S/err.txt"'
ok '~/both.txt has both, in order' 'report 2>&1 | cmp - "$S/both.txt"'
ok '~/history.txt kept its first line' '[ "$(head -n 1 "$S/history.txt")" = "kept from last week" ]'
ok '~/history.txt gained the standard output' '[ "$(tail -n +2 "$S/history.txt" | head -n 2)" = "$(report 2>/dev/null)" ]'
ok '~/made holds exactly the four files' '[ "$(ls -1 "$S/made" | LC_ALL=C sort)" = "$(LC_ALL=C sort "$S/names.txt")" ]'
finish
