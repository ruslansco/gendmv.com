#!/bin/bash

# A script to rename an app and folders, preserving case.
# It takes four arguments: old_lowercase, old_CamelCase, new_lowercase, new_CamelCase.
# Example: ./rename_app.sh devdmv DevDMV gendmv GenDMV

# Check for the correct number of arguments
if [ "$#" -ne 4 ]; then
    echo "Usage: $0 <old_lowercase> <old_CamelCase> <new_lowercase> <new_CamelCase>"
    exit 1
fi

old_lower=$1
old_camel=$2
new_lower=$3
new_camel=$4

echo "Searching for and replacing '$old_lower' with '$new_lower' in files..."
echo "Searching for and replacing '$old_camel' with '$new_camel' in files..."

# Use find and gsed for in-place replacement, handling case.
# Exclude .git and the script itself to prevent issues.
find . -type f -not -path "./.git/*" -not -name "$(basename "$0")" -print0 | xargs -0 gsed -i.bak -E "s/\b$old_lower\b/$new_lower/g"
find . -type f -not -path "./.git/*" -not -name "$(basename "$0")" -print0 | xargs -0 gsed -i.bak -E "s/\b$old_camel\b/$new_camel/g"

echo "File content replacement complete. Now renaming directories..."

# Find and rename directories from the deepest level up.
# This loop is more reliable for directory renaming.
find . -type d -not -path "./.git/*" | sort -r | while read dir; do
    # Check if the directory name contains the old lowercase or CamelCase name
    if [[ "$dir" =~ $old_lower ]]; then
        mv "$dir" "$(echo "$dir" | sed -E "s/$old_lower/$new_lower/g")"
    fi
    if [[ "$dir" =~ $old_camel ]]; then
        mv "$dir" "$(echo "$dir" | sed -E "s/$old_camel/$new_camel/g")"
    fi
done

echo "Directory renaming complete."
echo "Backup files with a .bak extension have been created."
echo "Review all changes carefully and remove the backup files when you're done."
#!/bin/bash

# A script to rename an app and folders, preserving case.
# It takes four arguments: old_lowercase, old_CamelCase, new_lowercase, new_CamelCase.
# Example: ./rename_app.sh devdmv DevDMV gendmv GenDMV

# Check for the correct number of arguments
if [ "$#" -ne 4 ]; then
    echo "Usage: $0 <old_lowercase> <old_CamelCase> <new_lowercase> <new_CamelCase>"
    exit 1
fi

old_lower=$1
old_camel=$2
new_lower=$3
new_camel=$4

echo "Searching for and replacing '$old_lower' with '$new_lower' in files..."
echo "Searching for and replacing '$old_camel' with '$new_camel' in files..."

# Use find and gsed for in-place replacement, handling case.
# Exclude .git and the script itself to prevent issues.
find . -type f -not -path "./.git/*" -not -name "$(basename "$0")" -print0 | xargs -0 gsed -i.bak -E "s/\b$old_lower\b/$new_lower/g"
find . -type f -not -path "./.git/*" -not -name "$(basename "$0")" -print0 | xargs -0 gsed -i.bak -E "s/\b$old_camel\b/$new_camel/g"

echo "File content replacement complete. Now renaming directories..."

# Find and rename directories from the deepest level up.
# This loop is more reliable for directory renaming.
find . -type d -not -path "./.git/*" | sort -r | while read dir; do
    # Check if the directory name contains the old lowercase or CamelCase name
    if [[ "$dir" =~ $old_lower ]]; then
        mv "$dir" "$(echo "$dir" | sed -E "s/$old_lower/$new_lower/g")"
    fi
    if [[ "$dir" =~ $old_camel ]]; then
        mv "$dir" "$(echo "$dir" | sed -E "s/$old_camel/$new_camel/g")"
    fi
done

echo "Directory renaming complete."
echo "Backup files with a .bak extension have been created."
echo "Review all changes carefully and remove the backup files when you're done."#!/bin/bash

# A script to rename an app and folders, preserving case.
# It takes four arguments: old_lowercase, old_CamelCase, new_lowercase, new_CamelCase.
# Example: ./rename_app.sh devdmv DevDMV gendmv GenDMV

# Check for the correct number of arguments
if [ "$#" -ne 4 ]; then
    echo "Usage: $0 <old_lowercase> <old_CamelCase> <new_lowercase> <new_CamelCase>"
    exit 1
fi

old_lower=$1
old_camel=$2
new_lower=$3
new_camel=$4

echo "Searching for and replacing '$old_lower' with '$new_lower' in files..."
echo "Searching for and replacing '$old_camel' with '$new_camel' in files..."

# Use find and gsed for in-place replacement, handling case.
# Exclude .git and the script itself to prevent issues.
find . -type f -not -path "./.git/*" -not -name "$(basename "$0")" -print0 | xargs -0 gsed -i.bak -E "s/\b$old_lower\b/$new_lower/g"
find . -type f -not -path "./.git/*" -not -name "$(basename "$0")" -print0 | xargs -0 gsed -i.bak -E "s/\b$old_camel\b/$new_camel/g"

echo "File content replacement complete. Now renaming directories..."

# Find and rename directories from the deepest level up.
# This loop is more reliable for directory renaming.
find . -type d -not -path "./.git/*" | sort -r | while read dir; do
    # Check if the directory name contains the old lowercase or CamelCase name
    if [[ "$dir" =~ $old_lower ]]; then
        mv "$dir" "$(echo "$dir" | sed -E "s/$old_lower/$new_lower/g")"
    fi
    if [[ "$dir" =~ $old_camel ]]; then
        mv "$dir" "$(echo "$dir" | sed -E "s/$old_camel/$new_camel/g")"
    fi
done

echo "Directory renaming complete."
echo "Backup files with a .bak extension have been created."
echo "Review all changes carefully and remove the backup files when you're done."

find . -type f -name "*.bak" -delete