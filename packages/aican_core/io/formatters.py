"""
Output Formatters for AI/O System

Implements specialized formatters for different output formats including text,
JSON, HTML, Markdown, tables, charts, and streaming outputs.
"""

import asyncio
import json
import html
from typing import Any, Dict, List, Optional, Union, AsyncIterator
from datetime import datetime
import io
import csv
from collections import defaultdict

# Import core components
from .core import (
    OutputFormatter, IOContext, IOResult, IOType,
    ProcessingMode, ValidationResult
)

# Optional imports for advanced formatting
try:
    import pandas as pd
    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False

try:
    import matplotlib.pyplot as plt
    import matplotlib
    matplotlib.use('Agg')  # Non-interactive backend
    PLOTTING_AVAILABLE = True
except ImportError:
    PLOTTING_AVAILABLE = False

try:
    from jinja2 import Template, Environment, FileSystemLoader
    JINJA_AVAILABLE = True
except ImportError:
    JINJA_AVAILABLE = False


class TextFormatter(OutputFormatter):
    """Basic text output formatter with wrapping and alignment"""
    
    def __init__(self, width: int = 80, indent: int = 0, align: str = 'left'):
        super().__init__("TextFormatter")
        self.width = width
        self.indent = indent
        self.align = align
        
        self.register_formatter(IOType.TEXT, self._format_text)
    
    async def transform(self, data: Any, from_type: IOType, to_type: IOType) -> Any:
        """Transform data between types"""
        if to_type == IOType.TEXT:
            return str(data)
        return data
    
    async def _format_text(self, data: Any, context: IOContext) -> str:
        """Format as plain text"""
        # Convert to string if needed
        if not isinstance(data, str):
            data = str(data)
        
        # Apply indentation
        if self.indent > 0:
            indent_str = ' ' * self.indent
            lines = data.split('\n')
            data = '\n'.join(indent_str + line for line in lines)
        
        # Apply width wrapping
        if self.width > 0:
            lines = []
            for line in data.split('\n'):
                if len(line) <= self.width:
                    lines.append(line)
                else:
                    # Simple word wrapping
                    words = line.split()
                    current_line = []
                    current_length = 0
                    
                    for word in words:
                        if current_length + len(word) + 1 <= self.width:
                            current_line.append(word)
                            current_length += len(word) + 1
                        else:
                            lines.append(' '.join(current_line))
                            current_line = [word]
                            current_length = len(word)
                    
                    if current_line:
                        lines.append(' '.join(current_line))
            
            data = '\n'.join(lines)
        
        # Apply alignment
        if self.align != 'left':
            lines = data.split('\n')
            if self.align == 'center':
                data = '\n'.join(line.center(self.width) for line in lines)
            elif self.align == 'right':
                data = '\n'.join(line.rjust(self.width) for line in lines)
        
        return data


class JSONFormatter(OutputFormatter):
    """JSON output formatter with pretty printing and filtering"""
    
    def __init__(self, indent: int = 2, sort_keys: bool = True, 
                 exclude_fields: List[str] = None):
        super().__init__("JSONFormatter")
        self.indent = indent
        self.sort_keys = sort_keys
        self.exclude_fields = exclude_fields or []
        
        self.register_formatter(IOType.JSON, self._format_json)
        self.add_filter(self._filter_sensitive_data)
    
    async def _filter_sensitive_data(self, data: Any, context: IOContext) -> Any:
        """Filter out sensitive fields"""
        if isinstance(data, dict):
            filtered = {}
            for key, value in data.items():
                if key not in self.exclude_fields:
                    if isinstance(value, dict):
                        filtered[key] = await self._filter_sensitive_data(value, context)
                    else:
                        filtered[key] = value
            return filtered
        elif isinstance(data, list):
            return [await self._filter_sensitive_data(item, context) for item in data]
        return data
    
    async def _format_json(self, data: Any, context: IOContext) -> str:
        """Format as JSON"""
        try:
            return json.dumps(
                data,
                indent=self.indent,
                sort_keys=self.sort_keys,
                ensure_ascii=False,
                default=str  # Convert non-serializable objects to string
            )
        except Exception as e:
            self.logger.error(f"JSON formatting error: {e}")
            return json.dumps({"error": str(e), "data": str(data)})
    
    async def transform(self, data: Any, from_type: IOType, to_type: IOType) -> Any:
        """Transform data between types"""
        return data


class HTMLFormatter(OutputFormatter):
    """HTML output formatter with templating support"""
    
    def __init__(self, template: Optional[str] = None, escape: bool = True):
        super().__init__("HTMLFormatter")
        self.template = template
        self.escape = escape
        
        self.register_formatter(IOType.TEXT, self._format_html)
        self.register_formatter(IOType.STRUCTURED, self._format_structured_html)
    
    async def _format_html(self, data: Any, context: IOContext) -> str:
        """Format as HTML"""
        if not isinstance(data, str):
            data = str(data)
        
        if self.escape:
            data = html.escape(data)
        
        # Convert newlines to <br>
        data = data.replace('\n', '<br>\n')
        
        if self.template:
            if JINJA_AVAILABLE:
                template = Template(self.template)
                return template.render(content=data, context=context)
            else:
                # Simple template replacement
                return self.template.replace('{{content}}', data)
        
        return f"<div>{data}</div>"
    
    async def _format_structured_html(self, data: Dict, context: IOContext) -> str:
        """Format structured data as HTML"""
        html_parts = ['<div class="structured-data">']
        
        for key, value in data.items():
            if self.escape:
                key = html.escape(str(key))
                value = html.escape(str(value))
            
            html_parts.append(f'<div class="field">')
            html_parts.append(f'<span class="key">{key}:</span>')
            html_parts.append(f'<span class="value">{value}</span>')
            html_parts.append('</div>')
        
        html_parts.append('</div>')
        return '\n'.join(html_parts)

    async def transform(self, data: Any, from_type: IOType, to_type: IOType) -> Any:
        """Transform data between types"""
        return data

class MarkdownFormatter(OutputFormatter):
    """Markdown output formatter with table and code block support"""
    
    def __init__(self, flavor: str = 'github'):
        super().__init__("MarkdownFormatter")
        self.flavor = flavor
        
        self.register_formatter(IOType.MARKDOWN, self._format_markdown)
        self.register_formatter(IOType.STRUCTURED, self._format_structured_markdown)
    
    async def _format_markdown(self, data: Any, context: IOContext) -> str:
        """Format as Markdown"""
        if isinstance(data, dict):
            return await self._format_structured_markdown(data, context)
        
        return str(data)
    
    async def _format_structured_markdown(self, data: Dict, context: IOContext) -> str:
        """Format structured data as Markdown"""
        md_parts = []
        
        # Title from context if available
        title = context.metadata.custom_attributes.get('title', 'Output')
        md_parts.append(f"# {title}\n")
        
        # Metadata section
        md_parts.append("## Metadata")
        md_parts.append(f"- **Generated**: {datetime.now().isoformat()}")
        md_parts.append(f"- **Agent**: {context.agent_id}")
        if context.workflow_id:
            md_parts.append(f"- **Workflow**: {context.workflow_id}")
        md_parts.append("")
        
        # Data section
        md_parts.append("## Data")
        
        if isinstance(data, dict):
            for key, value in data.items():
                md_parts.append(f"### {key}")
                if isinstance(value, (list, dict)):
                    md_parts.append("```json")
                    md_parts.append(json.dumps(value, indent=2))
                    md_parts.append("```")
                else:
                    md_parts.append(str(value))
                md_parts.append("")
        else:
            md_parts.append(str(data))
        
        return '\n'.join(md_parts)


class TableFormatter(OutputFormatter):
    """Table output formatter for structured data"""
    
    def __init__(self, format: str = 'markdown', max_width: int = 120):
        super().__init__("TableFormatter")
        self.format = format
        self.max_width = max_width
        
        self.register_formatter(IOType.STRUCTURED, self._format_table)
    
    async def _format_table(self, data: Any, context: IOContext) -> str:
        """Format data as table"""
        if PANDAS_AVAILABLE and isinstance(data, (dict, list)):
            # Use pandas for better table formatting
            df = pd.DataFrame(data)
            
            if self.format == 'markdown':
                return df.to_markdown(index=False)
            elif self.format == 'html':
                return df.to_html(index=False, classes='data-table')
            elif self.format == 'csv':
                return df.to_csv(index=False)
            else:
                return df.to_string(index=False, max_colwidth=self.max_width)
        
        # Fallback to simple formatting
        if isinstance(data, list) and data and isinstance(data[0], dict):
            # List of dicts - create table
            headers = list(data[0].keys())
            rows = []
            
            # Calculate column widths
            col_widths = {}
            for header in headers:
                col_widths[header] = len(str(header))
                for row in data:
                    col_widths[header] = max(col_widths[header], 
                                            len(str(row.get(header, ''))))
            
            # Format header
            if self.format == 'markdown':
                header_row = '|' + '|'.join(str(h).center(col_widths[h]) 
                                           for h in headers) + '|'
                separator = '|' + '|'.join('-' * col_widths[h] for h in headers) + '|'
                rows.extend([header_row, separator])
            else:
                header_row = ' | '.join(str(h).ljust(col_widths[h]) for h in headers)
                separator = '-+-'.join('-' * col_widths[h] for h in headers)
                rows.extend([header_row, separator])
            
            # Format data rows
            for row_data in data:
                if self.format == 'markdown':
                    row = '|' + '|'.join(str(row_data.get(h, '')).ljust(col_widths[h]) 
                                       for h in headers) + '|'
                else:
                    row = ' | '.join(str(row_data.get(h, '')).ljust(col_widths[h]) 
                                   for h in headers)
                rows.append(row)
            
            return '\n'.join(rows)
        
        # Not tabular data
        return str(data)

    async def transform(self, data: Any, from_type: IOType, to_type: IOType) -> Any:
        """Transform data between types"""
        return data

class ChartFormatter(OutputFormatter):
    """Chart output formatter for data visualization"""
    
    def __init__(self, chart_type: str = 'line', size: tuple = (10, 6)):
        super().__init__("ChartFormatter")
        self.chart_type = chart_type
        self.size = size
        
        self.register_formatter(IOType.STRUCTURED, self._format_chart)
    
    async def _format_chart(self, data: Any, context: IOContext) -> Union[str, bytes]:
        """Format data as chart"""
        if not PLOTTING_AVAILABLE:
            return "Chart formatting unavailable (matplotlib not installed)"
        
        try:
            plt.figure(figsize=self.size)
            
            if isinstance(data, dict):
                # Simple x,y data
                if 'x' in data and 'y' in data:
                    x = data['x']
                    y = data['y']
                    
                    if self.chart_type == 'line':
                        plt.plot(x, y)
                    elif self.chart_type == 'bar':
                        plt.bar(x, y)
                    elif self.chart_type == 'scatter':
                        plt.scatter(x, y)
                    
                    plt.xlabel(data.get('xlabel', 'X'))
                    plt.ylabel(data.get('ylabel', 'Y'))
                    plt.title(data.get('title', 'Chart'))
                
                # Multiple series
                elif 'series' in data:
                    for series in data['series']:
                        if self.chart_type == 'line':
                            plt.plot(series.get('x', []), series.get('y', []), 
                                   label=series.get('name', 'Series'))
                    plt.legend()
            
            # Save to bytes
            buffer = io.BytesIO()
            plt.savefig(buffer, format='png', bbox_inches='tight')
            plt.close()
            
            buffer.seek(0)
            return buffer.getvalue()
            
        except Exception as e:
            self.logger.error(f"Chart formatting error: {e}")
            return f"Chart generation failed: {str(e)}"
    
    async def transform(self, data: Any, from_type: IOType, to_type: IOType) -> Any:
        """Transform data between types"""
        return data


class StreamingFormatter(OutputFormatter):
    """Streaming output formatter for real-time data"""
    
    def __init__(self, chunk_size: int = 1024, format: str = 'text'):
        super().__init__("StreamingFormatter")
        self.chunk_size = chunk_size
        self.format = format
        
        self.register_formatter(IOType.STREAM, self._format_stream)
    
    async def _format_stream(self, data: AsyncIterator, context: IOContext) -> AsyncIterator[str]:
        """Format streaming data"""
        async for chunk in data:
            if self.format == 'json':
                # JSON Lines format for streaming
                yield json.dumps(chunk) + '\n'
            elif self.format == 'csv':
                # CSV format
                if isinstance(chunk, dict):
                    output = io.StringIO()
                    writer = csv.DictWriter(output, fieldnames=chunk.keys())
                    writer.writerow(chunk)
                    yield output.getvalue()
                else:
                    yield str(chunk) + '\n'
            else:
                # Plain text
                yield str(chunk)
    
    async def process_stream(self, stream: AsyncIterator, context: IOContext) -> AsyncIterator[str]:
        """Process streaming data with formatting"""
        buffer = []
        buffer_size = 0
        
        async for formatted_chunk in self._format_stream(stream, context):
            buffer.append(formatted_chunk)
            buffer_size += len(formatted_chunk)
            
            # Flush buffer when it reaches chunk size
            if buffer_size >= self.chunk_size:
                yield ''.join(buffer)
                buffer = []
                buffer_size = 0
        
        # Flush remaining buffer
        if buffer:
            yield ''.join(buffer)
    
    async def transform(self, data: Any, from_type: IOType, to_type: IOType) -> Any:
        """Transform data between types"""
        return data