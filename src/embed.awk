# Ordinary embeds omit section markers. For emit-ir, supply pairs of
# feature names and C fragments in dependency order.
/^\/\/ IR: / {
    if (ir) {
        section = $3
        if (section != "-") {
            if (count++) print ","
            print "\"" section "\","
        }
    }
    next
}
ir && section == "-" { next }
chunks && NR > 1 && NR % chunks == 1 { print "," }
{ gsub(/"/, "\\\""); print "\"" $0 "\\n\"" }
