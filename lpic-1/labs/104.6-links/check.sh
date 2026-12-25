a=$S/app
ok 'current leads to releases/v2' '[ "$(readlink -f $a/current)" = "$a/releases/v2" ]'
ok 'it uses a relative path' '[[ "$(readlink $a/current)" != /* ]]'
ok 'there is no stray link inside releases/v1' '[ -z "$(ls -A $a/releases/v1)" ]'
ok 'backup/notes.txt is a hard link to notes.txt' '[ ! -L $a/backup/notes.txt ] && [ $a/backup/notes.txt -ef $a/notes.txt ]'
ok 'other_name is right' '[ "$(answer other_name)" = "$a/data/cache/7f3a.tmp" ]'
ok 'the dead links are gone' '[ -z "$(find $a/links -xtype l)" ]'
ok 'the working links are still there' '[ -L $a/links/notes ] && [ -L $a/links/new ]'
finish
