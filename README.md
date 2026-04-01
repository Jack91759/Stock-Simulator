# StockSim - Stock Trading Simulator

A web-based stock trading simulator built with Flask that allows users to practice trading real stocks with virtual currency. Users can buy and sell stocks, track their portfolio performance, compete on a leaderboard, and transfer funds with other players.

## Features

### Core Trading Features
- **Real-time Stock Data**: Fetch live stock prices using the yfinance API
- **Buy/Sell Orders**: Purchase and sell stocks directly from the dashboard
- **Portfolio Management**: Track all holdings with real-time valuations
- **Price Caching**: Optimized price lookups with 60-second cache TTL to minimize API calls
- **Price Charts**: Interactive stock charts with multiple time ranges (1d, 1w, 1m, 3m, 1y)

### User Management
- **User Registration & Login**: Secure authentication with password hashing
- **Dashboard**: View portfolio holdings, cash balance, daily returns, and recent transactions
- **Stock Pages**: Detailed stock information pages with individual holdings data
- **Fund Transfers**: Send virtual money to other players
- **Leaderboard**: Global ranking system based on total portfolio value

### Admin Panel
- **User Management**: View all users and their balances
- **Reset User Accounts**: Reset any user's portfolio to starting state ($100,000)
- **Edit User Details**: Modify user information and cash balances
- **Delete Users**: Remove users from the system

## Tech Stack

- **Backend**: Flask, SQLAlchemy ORM
- **Database**: SQLite
- **Authentication**: Flask-Login with werkzeug password hashing
- **Stock Data**: yfinance API
- **Frontend**: Jinja2 templates, HTML/CSS/JavaScript
- **Security**: Session-based authentication, login requirements on protected routes

## Project Structure

```
StockSim/
├── flask_app.py          # Main Flask application with all routes
├── models.py             # Database models (User, Transaction)
├── stocks.db             # SQLite database (auto-generated)
└── templates/
    ├── base.html         # Base template with navigation
    ├── dashboard.html    # Main user dashboard
    ├── login.html        # User login page
    ├── register.html     # User registration page
    ├── stock.html        # Individual stock details page
    ├── admin.html        # Admin panel
    ├── leaderboard.html  # Global rankings
    └── send.html         # Money transfer page
```

## Installation

### Prerequisites
- Python 3.7 or higher
- pip (Python package manager)

### Setup Instructions

1. **Clone or download the project**
   ```bash
   cd StockSim
   ```

2. **Install required dependencies**
   ```bash
   pip install flask flask-sqlalchemy flask-login werkzeug yfinance
   ```

3. **Initialize the database**
   The database will be automatically created on first run.

## Running the Application

Start the Flask development server:

```bash
python flask_app.py
```

The application will be available at: `http://localhost:5000`

**Default Behavior**: The first user to access the admin panel becomes an admin.

## Usage Guide

### Getting Started
1. **Register** a new account with a username and password
2. **Login** with your credentials
3. You'll start with **$100,000** in virtual cash

### Trading
1. Go to the **Dashboard** to see your portfolio
2. Search for a stock symbol (e.g., AAPL, GOOGL, TSLA)
3. Enter the number of shares and click **Buy** or **Sell**
4. Your holdings will update immediately with real-time stock prices

### Viewing Stock Details
- Click on a stock symbol or use the stock search to view detailed information
- See current price, your holdings, and price charts with different time ranges

### Portfolio Management
- **Dashboard**: View all holdings, total portfolio value, and daily returns
- **Recent Transactions**: See your last 50 trading activities
- **Cash Balance**: Track your available cash for trading

### Transferring Funds
- Go to the **Send Money** page
- Enter a username and amount
- Funds are transferred instantly

### Leaderboard
- View the global rankings of all active players
- Rankings are based on total portfolio value (cash + holdings)
- Accounts with the default $100,000 balance are hidden

## Database Schema

### User Model
- `id`: Primary key
- `username`: Unique username
- `password`: Hashed password
- `cash`: Available cash balance (default: $100,000)
- `is_admin`: Admin privileges flag

### Transaction Model
- `id`: Primary key
- `user_id`: Foreign key to User
- `symbol`: Stock ticker symbol
- `shares`: Number of shares (positive for buys, negative for sells)
- `price`: Price per share at transaction time
- `timestamp`: Transaction date/time

## API Endpoints

### Public (Unauthenticated)
- `POST /register` - Create a new account
- `POST /login` - Login to an account

### Protected Routes (Requires Login)
- `GET /dashboard` - View portfolio and trading interface
- `POST /dashboard` - Execute buy/sell orders
- `GET /stock/<symbol>` - View individual stock details
- `GET /leaderboard` - View global rankings
- `POST /send` - Transfer money to another user
- `GET /api/live` - Get live price data for holdings (JSON)
- `GET /api/chart/<symbol>/<range>` - Get historical price data for charts

### Admin Routes
- `GET /admin` - Admin panel
- `POST /admin/reset/<user_id>` - Reset user account
- `GET /admin/users` - View all users
- `GET /admin/edit_user/<user_id>` - Edit user information
- `GET /admin/delete_user/<user_id>` - Delete a user

## Features in Detail

### Real-time Price Updates
The application uses a price cache to minimize API calls to yfinance. Prices are cached for 60 seconds before refreshing.

### Portfolio Calculation
Daily returns are calculated by comparing today's portfolio total with yesterday's closing prices, showing your performance as a percentage.

### Error Handling
- Invalid stock symbols show helpful error messages
- Insufficient balance prevents invalid transactions
- User validation prevents sending money to non-existent accounts

## Security Notes

- Passwords are hashed using werkzeug's security functions
- The SECRET_KEY should be changed in production (currently hardcoded for testing)
- Database credentials are hardcoded; configure environment variables for production
- Consider implementing HTTPS, CSRF protection, and rate limiting for production use

## Future Enhancements

- Implement more advanced charting with candlestick data
- Add portfolio performance analytics and statistics
- Implement broker fees and dividend yields
- Add watchlist functionality
- Real-time WebSocket updates instead of polling
- Email notifications for trading activity
- Advanced order types (limit orders, stop losses)

## License

This project is open source and available for educational purposes.

## Troubleshooting

**"Invalid or unavailable stock symbol"**
- Ensure the stock symbol is valid and publicly traded
- Check your internet connection for yfinance API access

**"User not found" when sending money**
- Verify the recipient's username is spelled correctly
- Usernames are case-sensitive

**Database errors**
- Delete `stocks.db` and restart to reset the database
- Ensure you have write permissions in the project directory
