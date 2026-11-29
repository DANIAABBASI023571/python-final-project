#include <iostream>
#include <string>
using namespace std;

class BankAccount {
    private:
        string accountHolder;
        int accountNumber;
        double balance;
        bool isActive;

    public:
        BankAccount(string h, int n, double b) {
            accountHolder = h;
            accountNumber = n;
            balance = b;
            isActive = true;
        }

        void depositMoney(double amount) {
            if (isActive) {
                balance = balance + amount;
                cout << "Money deposited successfully!" << endl;
            }
            else {
                cout << "Account is closed!" << endl;
            }
        }

        void closeAccount() {
            if (isActive) {
                isActive = false;
                cout << "Account closed successfully!" << endl;
            }
            else {
                cout << "Account is already closed!" << endl;
            }
        }
};

int main() {
    BankAccount b1("Dania", 12345, 5000);

    b1.depositMoney(1000);
    b1.closeAccount();

    return 0;
}
