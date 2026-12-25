ni() { ps -o ni= -C "$1" | head -n 1 | tr -d ' '; }
ok 'crunch has the nice value 10' '[ "$(ni crunch)" = 10 ]'
ok 'important has the nice value -5' '[ "$(ni important)" = -5 ]'
ok 'indexer runs with the nice value 15' '[ "$(ni indexer)" = 15 ]'
ok 'default_nice is right' '[ "$(answer default_nice)" = 0 ]'
finish
