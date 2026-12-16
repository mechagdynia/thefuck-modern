from thefuck.utils import for_app


@for_app('man', at_least=1)
def match(command):
    return True


def get_new_command(command):
    # Regression test for nvbn/thefuck#1629: only flip an explicit man-page
    # section argument (`man 3 foo`, `man -s 3 foo`, `man -s3 foo`), never
    # digits embedded in the page name (`man python3` must stay `man python3`).
    parts = command.script_parts
    section_index = None
    for index, part in enumerate(parts[1:-1], start=1):
        if part in ('2', '3') or (part.startswith('-s')
                                  and part[2:] in ('2', '3')):
            section_index = index
            break
    if section_index is not None:
        part = parts[section_index]
        if part.startswith('-s'):
            flipped = '-s' + ('2' if part == '-s3' else '3')
        else:
            flipped = '2' if part == '3' else '3'
        new_parts = parts[:section_index] + [flipped] + parts[section_index + 1:]
        return ' '.join(new_parts)

    last_arg = parts[-1]
    help_command = last_arg + ' --help'

    # If there are no man pages for last_arg, suggest `last_arg --help` instead.
    # Otherwise, suggest `--help` after suggesting other man page sections.
    if command.output.strip() == 'No manual entry for ' + last_arg:
        return [help_command]

    split_cmd2 = command.script_parts
    split_cmd3 = split_cmd2[:]

    split_cmd2.insert(1, ' 2 ')
    split_cmd3.insert(1, ' 3 ')

    return [
        "".join(split_cmd3),
        "".join(split_cmd2),
        help_command,
    ]
