f=$S/letter.txt
ok 'the DELETE line is gone' '! grep "^DELETE" $f'
ok 'the first line is also the last' '[ "$(tail -n 1 $f)" = "The color letter" ] && [ "$(head -n 1 $f)" = "The color letter" ]'
ok 'no colour is left' '! grep -i colour $f && [ "$(grep -o "color" $f | wc -l)" = 5 ]'
ok 'the new line is in its place' '[ "$(sed -n 3p $f)" = "Welcome back." ]'
ok 'nothing else changed' '[ "$(wc -l <$f)" = 6 ]'
ok 'vi was closed properly' '[ ! -e "$S/.letter.txt.swp" ]'
ok 'vi is your editor in a new login' '[[ "$(as_student "echo \${VISUAL:-\$EDITOR}")" =~ (^|/)vim?$ ]]'
finish
