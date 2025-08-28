"""
Export Service for CSV, Excel, and PDF formats
"""

import os
import csv
import io
import tempfile
from datetime import datetime
from typing import List
from flask import send_file, current_app
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch

class ExportService:
    """Service for exporting orders to various formats"""
    
    def __init__(self):
        self.temp_dir = tempfile.gettempdir()
        self.export_dir = os.path.join(self.temp_dir, 'dashboard_exports')
        os.makedirs(self.export_dir, exist_ok=True)
    
    def export_to_csv(self, orders: List) -> tuple:
        """
        Export orders to CSV format
        
        Args:
            orders: List of Order objects
            
        Returns:
            tuple: (csv_content, filename)
        """
        try:
            # Create filename with timestamp
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'orders_export_{timestamp}.csv'
            filepath = os.path.join(self.export_dir, filename)
            
            # Define CSV headers
            headers = [
                'Order ID', 'External ID', 'API Source', 'Network', 
                'Amount', 'Data Volume', 'Status', 'Customer Name', 
                'Customer Phone', 'Customer Email', 'Order Date', 
                'Processed Date', 'Transaction ID', 'Reference Number', 'Notes'
            ]
            
            # Write CSV file
            with open(filepath, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow(headers)
                
                for order in orders:
                    writer.writerow([
                        order.id,
                        order.external_id,
                        order.api_source.value,
                        order.network.value,
                        order.amount,
                        order.data_volume or '',
                        order.status.value,
                        order.customer_name or '',
                        order.customer_phone or '',
                        order.customer_email or '',
                        order.order_date.isoformat() if order.order_date else '',
                        order.processed_date.isoformat() if order.processed_date else '',
                        order.transaction_id or '',
                        order.reference_number or '',
                        order.notes or ''
                    ])
            
            # Read file content for return
            with open(filepath, 'r', encoding='utf-8') as f:
                csv_content = f.read()
            
            return csv_content, filename
            
        except Exception as e:
            raise Exception(f"Error exporting to CSV: {e}")
    
    def export_to_excel(self, orders: List) -> str:
        """
        Export orders to Excel format
        
        Args:
            orders: List of Order objects
            
        Returns:
            str: filename
        """
        try:
            # Create filename with timestamp
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'orders_export_{timestamp}.xlsx'
            filepath = os.path.join(self.export_dir, filename)
            
            # Prepare data for DataFrame
            data = []
            for order in orders:
                data.append({
                    'Order ID': order.id,
                    'External ID': order.external_id,
                    'API Source': order.api_source.value,
                    'Network': order.network.value,
                    'Amount': order.amount,
                    'Data Volume': order.data_volume or '',
                    'Status': order.status.value,
                    'Customer Name': order.customer_name or '',
                    'Customer Phone': order.customer_phone or '',
                    'Customer Email': order.customer_email or '',
                    'Order Date': order.order_date.isoformat() if order.order_date else '',
                    'Processed Date': order.processed_date.isoformat() if order.processed_date else '',
                    'Transaction ID': order.transaction_id or '',
                    'Reference Number': order.reference_number or '',
                    'Notes': order.notes or ''
                })
            
            # Create DataFrame and export to Excel
            df = pd.DataFrame(data)
            
            # Create Excel writer with multiple sheets
            with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
                # Main orders sheet
                df.to_excel(writer, sheet_name='Orders', index=False)
                
                # Summary sheet
                summary_data = self._create_summary_data(orders)
                summary_df = pd.DataFrame(summary_data)
                summary_df.to_excel(writer, sheet_name='Summary', index=False)
                
                # Format worksheets
                workbook = writer.book
                orders_worksheet = writer.sheets['Orders']
                summary_worksheet = writer.sheets['Summary']
                
                # Auto-adjust column widths
                for worksheet in [orders_worksheet, summary_worksheet]:
                    for column in worksheet.columns:
                        max_length = 0
                        column_letter = column[0].column_letter
                        for cell in column:
                            try:
                                if len(str(cell.value)) > max_length:
                                    max_length = len(str(cell.value))
                            except:
                                pass
                        adjusted_width = min(max_length + 2, 50)
                        worksheet.column_dimensions[column_letter].width = adjusted_width
            
            return filename
            
        except Exception as e:
            raise Exception(f"Error exporting to Excel: {e}")
    
    def export_to_pdf(self, orders: List) -> str:
        """
        Export orders to PDF format
        
        Args:
            orders: List of Order objects
            
        Returns:
            str: filename
        """
        try:
            # Create filename with timestamp
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'orders_export_{timestamp}.pdf'
            filepath = os.path.join(self.export_dir, filename)
            
            # Create PDF document
            doc = SimpleDocTemplate(filepath, pagesize=A4)
            story = []
            
            # Styles
            styles = getSampleStyleSheet()
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=16,
                spaceAfter=30,
                alignment=1  # Center alignment
            )
            
            # Title
            title = Paragraph("Data Orders Export Report", title_style)
            story.append(title)
            story.append(Spacer(1, 20))
            
            # Export info
            export_info = Paragraph(f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal'])
            story.append(export_info)
            story.append(Paragraph(f"Total Orders: {len(orders)}", styles['Normal']))
            story.append(Spacer(1, 20))
            
            # Summary section
            summary_data = self._create_summary_data(orders)
            if summary_data:
                story.append(Paragraph("Summary", styles['Heading2']))
                
                # Create summary table
                summary_table_data = [['Metric', 'Value']]
                for item in summary_data:
                    summary_table_data.append([item['Metric'], str(item['Value'])])
                
                summary_table = Table(summary_table_data)
                summary_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 12),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black)
                ]))
                
                story.append(summary_table)
                story.append(Spacer(1, 30))
            
            # Orders table
            story.append(Paragraph("Orders Details", styles['Heading2']))
            
            # Prepare table data (limit columns for PDF width)
            table_data = [['ID', 'Network', 'Amount', 'Status', 'Customer Phone', 'Order Date']]
            
            for order in orders[:100]:  # Limit to first 100 orders for PDF
                table_data.append([
                    str(order.id),
                    order.network.value,
                    f"${order.amount:.2f}",
                    order.status.value,
                    order.customer_phone or 'N/A',
                    order.order_date.strftime('%Y-%m-%d') if order.order_date else 'N/A'
                ])
            
            # Create table
            table = Table(table_data)
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('FONTSIZE', (0, 1), (-1, -1), 8),
            ]))
            
            story.append(table)
            
            # Add note if orders were truncated
            if len(orders) > 100:
                story.append(Spacer(1, 20))
                note = Paragraph(f"Note: Only first 100 orders shown. Total orders: {len(orders)}", styles['Normal'])
                story.append(note)
            
            # Build PDF
            doc.build(story)
            
            return filename
            
        except Exception as e:
            raise Exception(f"Error exporting to PDF: {e}")
    
    def serve_file(self, filename: str):
        """
        Serve exported file for download
        
        Args:
            filename: Name of the file to serve
            
        Returns:
            Flask response object
        """
        try:
            filepath = os.path.join(self.export_dir, filename)
            
            if not os.path.exists(filepath):
                raise FileNotFoundError(f"File {filename} not found")
            
            # Determine mimetype based on file extension
            if filename.endswith('.csv'):
                mimetype = 'text/csv'
            elif filename.endswith('.xlsx'):
                mimetype = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            elif filename.endswith('.pdf'):
                mimetype = 'application/pdf'
            else:
                mimetype = 'application/octet-stream'
            
            return send_file(
                filepath,
                mimetype=mimetype,
                as_attachment=True,
                download_name=filename
            )
            
        except Exception as e:
            raise Exception(f"Error serving file: {e}")
    
    def _create_summary_data(self, orders: List) -> List[dict]:
        """Create summary data for orders"""
        try:
            if not orders:
                return []
            
            # Calculate summary statistics
            total_orders = len(orders)
            total_amount = sum(order.amount for order in orders)
            
            # Count by status
            status_counts = {}
            for order in orders:
                status = order.status.value
                status_counts[status] = status_counts.get(status, 0) + 1
            
            # Count by network
            network_counts = {}
            for order in orders:
                network = order.network.value
                network_counts[network] = network_counts.get(network, 0) + 1
            
            # Build summary data
            summary_data = [
                {'Metric': 'Total Orders', 'Value': total_orders},
                {'Metric': 'Total Amount', 'Value': f"${total_amount:.2f}"},
                {'Metric': 'Average Order Value', 'Value': f"${total_amount/total_orders:.2f}"},
            ]
            
            # Add status breakdown
            for status, count in status_counts.items():
                summary_data.append({'Metric': f'{status} Orders', 'Value': count})
            
            # Add network breakdown
            for network, count in network_counts.items():
                summary_data.append({'Metric': f'{network} Orders', 'Value': count})
            
            return summary_data
            
        except Exception as e:
            return []
    
    def cleanup_old_files(self, hours: int = 24):
        """
        Clean up old export files
        
        Args:
            hours: Files older than this many hours will be deleted
        """
        try:
            import time
            current_time = time.time()
            cutoff_time = current_time - (hours * 3600)
            
            for filename in os.listdir(self.export_dir):
                filepath = os.path.join(self.export_dir, filename)
                if os.path.isfile(filepath):
                    file_time = os.path.getmtime(filepath)
                    if file_time < cutoff_time:
                        os.remove(filepath)
                        
        except Exception as e:
            # Silently fail on cleanup errors
            pass
