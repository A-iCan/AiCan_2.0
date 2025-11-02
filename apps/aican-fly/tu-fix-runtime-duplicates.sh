#!/bin/bash
# Tu Agent - Runtime Duplicates Fix Script
# Systematically removes duplicate runtime declarations from API routes

echo "🎯 Tu Agent: Fixing runtime declaration duplicates..."

# Find all TypeScript API route files
find app/api -name "*.ts" -type f | while read -r file; do
    echo "Checking: $file"
    
    # Count runtime declarations in each file
    runtime_count=$(grep -c "export const runtime" "$file" 2>/dev/null || echo "0")
    
    if [ "$runtime_count" -gt 1 ]; then
        echo "⚠️  Found $runtime_count runtime declarations in $file - fixing..."
        
        # Create temp file with only the first runtime declaration
        {
            # First, add the runtime declaration at the top
            echo "export const runtime = 'nodejs';"
            echo ""
            
            # Then add all content except for runtime declarations
            grep -v "export const runtime" "$file"
        } > "$file.tmp"
        
        # Replace original file
        mv "$file.tmp" "$file"
        echo "✅ Fixed: $file"
    elif [ "$runtime_count" -eq 1 ]; then
        echo "✅ OK: $file (1 runtime declaration)"
    else
        echo "ℹ️  No runtime declarations in $file"
    fi
done

echo "🎯 Tu Agent: Runtime fix complete!"