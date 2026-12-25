ok 'the file * is gone' '[ ! -e "$S/shell/*" ]'
ok 'the other files are still there' 'cd "$S/shell" && [ -e alpha ] && [ -e beta ] && [ -e "two words" ]'
ok 'price $5.txt exists' '[ -f "$S/shell/price \$5.txt" ]'
ok 'its text is exactly right' '[ "$(cat "$S/shell/price \$5.txt")" = "It'\''s \"100%\" of \$HOME" ]'
ok '~/code.txt holds the code' '[ "$(cat "$S/code.txt")" = "$(STAGE=exam /opt/tools/bin/stage)" ]'
ok 'cd_type is right' '[[ "$(answer cd_type)" =~ builtin ]]'
ok 'kernel_release is right' '[ "$(answer kernel_release)" = "$(uname -r)" ]'
finish
