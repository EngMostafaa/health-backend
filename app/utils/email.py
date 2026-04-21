# app/utils/email.py
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional
from jinja2 import Template
from app.core.config import settings

class EmailService:
    
    @staticmethod
    async def send_email(
        to_email: str,
        subject: str,
        body: str,
        html_body: Optional[str] = None
    ):
        """Send email using SMTP"""
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = f"{settings.smtp_from_name} <{settings.smtp_from_email}>"
            msg["To"] = to_email
            
            # Attach plain text version
            msg.attach(MIMEText(body, "plain"))
            
            # Attach HTML version if provided
            if html_body:
                msg.attach(MIMEText(html_body, "html"))
            
            # Send email
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as server:
                server.starttls()
                server.login(settings.smtp_user, settings.smtp_password)
                server.send_message(msg)
            
            print(f"✅ Email sent to {to_email}")
            return True
            
        except Exception as e:
            print(f"❌ Failed to send email: {e}")
            return False
    
    @staticmethod
    async def send_verification_email(to_email: str, token: str):
        """Send email verification link"""
        verification_link = f"{settings.frontend_url}/verify-email?token={token}"
        
        subject = "Verify Your Email Address"
        
        # Plain text version
        body = f"""
        Hello!
        
        Please click the link below to verify your email address:
        {verification_link}
        
        This link will expire in 24 hours.
        
        If you didn't create an account, please ignore this email.
        
        Best regards,
        Health App Team
        """
        
        # HTML version
        html_template = """
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                .container { font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; }
                .header { background-color: #4CAF50; color: white; padding: 20px; text-align: center; }
                .content { padding: 20px; }
                .button { background-color: #4CAF50; color: white; padding: 12px 24px; text-decoration: none; border-radius: 4px; display: inline-block; }
                .footer { background-color: #f4f4f4; padding: 10px; text-align: center; font-size: 12px; color: #666; }
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Health App</h1>
                </div>
                <div class="content">
                    <h2>Verify Your Email Address</h2>
                    <p>Hello!</p>
                    <p>Please click the button below to verify your email address:</p>
                    <p style="text-align: center;">
                        <a href="{{ verification_link }}" class="button">Verify Email</a>
                    </p>
                    <p>Or copy this link: <a href="{{ verification_link }}">{{ verification_link }}</a></p>
                    <p>This link will expire in 24 hours.</p>
                    <p>If you didn't create an account, please ignore this email.</p>
                </div>
                <div class="footer">
                    <p>&copy; 2024 Health App. All rights reserved.</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        template = Template(html_template)
        html_body = template.render(verification_link=verification_link)
        
        return await EmailService.send_email(to_email, subject, body, html_body)
    
    @staticmethod
    async def send_password_reset_email(to_email: str, token: str):
        """Send password reset link"""
        reset_link = f"{settings.frontend_url}/reset-password?token={token}"
        
        subject = "Reset Your Password"
        
        body = f"""
        Hello!
        
        We received a request to reset your password. Click the link below to reset it:
        {reset_link}
        
        This link will expire in 1 hour.
        
        If you didn't request this, please ignore this email.
        
        Best regards,
        Health App Team
        """
        
        html_template = """
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                .container { font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; }
                .header { background-color: #ff9800; color: white; padding: 20px; text-align: center; }
                .content { padding: 20px; }
                .button { background-color: #ff9800; color: white; padding: 12px 24px; text-decoration: none; border-radius: 4px; display: inline-block; }
                .warning { background-color: #fff3cd; border: 1px solid #ffc107; padding: 15px; margin: 20px 0; border-radius: 4px; }
                .footer { background-color: #f4f4f4; padding: 10px; text-align: center; font-size: 12px; color: #666; }
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Health App</h1>
                </div>
                <div class="content">
                    <h2>Reset Your Password</h2>
                    <p>Hello!</p>
                    <p>We received a request to reset your password. Click the button below:</p>
                    <p style="text-align: center;">
                        <a href="{{ reset_link }}" class="button">Reset Password</a>
                    </p>
                    <div class="warning">
                        <strong>⚠️ Security Notice:</strong> This link will expire in 1 hour.
                    </div>
                    <p>If you didn't request this, please ignore this email.</p>
                </div>
                <div class="footer">
                    <p>&copy; 2024 Health App. All rights reserved.</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        template = Template(html_template)
        html_body = template.render(reset_link=reset_link)
        
        return await EmailService.send_email(to_email, subject, body, html_body)
    
    @staticmethod
    async def send_welcome_email(to_email: str, name: str):
        """Send welcome email after verification"""
        subject = "Welcome to Health App!"
        
        body = f"""
        Hello {name}!
        
        Welcome to Health App! We're excited to have you on board.
        
        Get started by:
        1. Complete your profile
        2. Add your first exercise
        3. Track your progress
        
        Best regards,
        Health App Team
        """
        
        html_template = """
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                .container { font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; }
                .header { background-color: #4CAF50; color: white; padding: 20px; text-align: center; }
                .content { padding: 20px; }
                .steps { background-color: #f9f9f9; padding: 15px; border-radius: 4px; margin: 20px 0; }
                .footer { background-color: #f4f4f4; padding: 10px; text-align: center; font-size: 12px; color: #666; }
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Welcome to Health App! 🎉</h1>
                </div>
                <div class="content">
                    <h2>Hello {{ name }}!</h2>
                    <p>Welcome to Health App! We're excited to have you on board.</p>
                    <div class="steps">
                        <h3>Get started by:</h3>
                        <ol>
                            <li>Complete your profile</li>
                            <li>Add your first exercise</li>
                            <li>Track your progress</li>
                        </ol>
                    </div>
                    <p>Start your fitness journey today!</p>
                </div>
                <div class="footer">
                    <p>&copy; 2024 Health App. All rights reserved.</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        template = Template(html_template)
        html_body = template.render(name=name)
        
        return await EmailService.send_email(to_email, subject, body, html_body)