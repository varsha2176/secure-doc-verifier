from ..config import settings


class EmailService:

    @staticmethod
    async def send_email(
        to_email: str,
        subject: str,
        body_html: str,
        body_text: str = None
    ) -> bool:
        """Send email using SMTP"""
        try:
            import aiosmtplib
            from email.mime.text import MIMEText
            from email.mime.multipart import MIMEMultipart

            message = MIMEMultipart("alternative")
            message["From"] = settings.EMAIL_FROM
            message["To"] = to_email
            message["Subject"] = subject

            if body_text:
                part1 = MIMEText(body_text, "plain")
                message.attach(part1)

            part2 = MIMEText(body_html, "html")
            message.attach(part2)

            await aiosmtplib.send(
                message,
                hostname=settings.SMTP_HOST,
                port=settings.SMTP_PORT,
                username=settings.SMTP_USER,
                password=settings.SMTP_PASSWORD,
                start_tls=True
            )

            return True

        except Exception as e:
            print(f"Email send error: {e}")
            return False

    @staticmethod
    async def send_verification_email(
        to_email: str,
        user_name: str,
        document_name: str,
        fraud_score: float,
        risk_level: str,
        document_id: int
    ) -> bool:
        """Send verification result email"""

        risk_color = {
            "low": "#28a745",
            "medium": "#ffc107",
            "high": "#dc3545"
        }.get(risk_level, "#6c757d")

        risk_message = {
            "low": "Your document appears authentic with minimal risk indicators.",
            "medium": "Your document shows some potential concerns. Manual review recommended.",
            "high": "Your document shows high risk indicators. Immediate review required."
        }.get(risk_level, "Analysis complete.")

        risk_icon = {
            "low": "✅",
            "medium": "⚠️",
            "high": "❌"
        }.get(risk_level, "📄")

        subject = f"Document Verification Complete - {document_name}"

        html_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: white; padding: 30px; text-align: center;
                    border-radius: 10px 10px 0 0;
                }}
                .content {{
                    background: #f8f9fa; padding: 30px;
                    border-radius: 0 0 10px 10px;
                }}
                .score-card {{
                    background: white; padding: 20px; border-radius: 8px;
                    margin: 20px 0; border-left: 4px solid {risk_color};
                }}
                .score {{ font-size: 48px; font-weight: bold; color: {risk_color}; }}
                .button {{
                    display: inline-block; padding: 12px 30px;
                    background: #667eea; color: white;
                    text-decoration: none; border-radius: 5px; margin-top: 20px;
                }}
                .footer {{ text-align: center; margin-top: 30px; color: #666; font-size: 14px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>🔐 Document Verification Complete</h1>
                </div>
                <div class="content">
                    <p>Hello <strong>{user_name}</strong>,</p>
                    <p>Your document <strong>{document_name}</strong> has been analyzed.</p>

                    <div class="score-card">
                        <h2>Fraud Analysis Results</h2>
                        <div class="score">{fraud_score:.1f}%</div>
                        <p><strong>Risk Level:</strong>
                            <span style="color: {risk_color}">
                                {risk_level.upper()}
                            </span>
                        </p>
                    </div>

                    <p>{risk_icon} {risk_message}</p>

                    <a href="http://localhost:3000" class="button">
                        View Full Details
                    </a>

                    <div class="footer">
                        <p>Document ID: #{document_id}</p>
                        <p>This is an automated message from Document Verification System</p>
                        <p>© 2026 Secure Document Verifier</p>
                    </div>
                </div>
            </div>
        </body>
        </html>
        """

        text_body = f"""
        Document Verification Complete

        Hello {user_name},

        Your document {document_name} has been analyzed.

        Fraud Score : {fraud_score:.1f}%
        Risk Level  : {risk_level.upper()}

        {risk_icon} {risk_message}

        View full details at: http://localhost:3000
        Document ID: #{document_id}
        """

        return await EmailService.send_email(
            to_email, subject, html_body, text_body
        )