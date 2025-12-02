
\c project

\echo '------------------------------------------------------------'
\echo 'TABLE: Administrator'
\echo 'This table stores all administrators.'
\echo 'Each row represents an admin responsible for managing merchants.'
\echo '------------------------------------------------------------'
SELECT * FROM Administrator ORDER BY aid;


\echo '------------------------------------------------------------'
\echo 'TABLE: Customer'
\echo 'This table stores all registered customers on the platform.'
\echo 'Each row includes name, email, phone, registration date,'
\echo 'and account status (active/inactive).'
\echo '------------------------------------------------------------'
SELECT * FROM Customer ORDER BY cid;


\echo '------------------------------------------------------------'
\echo 'TABLE: Merchant'
\echo 'This table stores all merchants registered on the platform.'
\echo 'Each row represents a unique merchant, including its admin,'
\echo 'business category, activation status, and registration date.'
\echo '------------------------------------------------------------'
SELECT * FROM Merchant ORDER BY mid;


\echo '------------------------------------------------------------'
\echo 'TABLE: Brand'
\echo 'This table stores brand-level information.'
\echo 'Each row includes a brand name and a description.'
\echo '------------------------------------------------------------'
SELECT * FROM Brand ORDER BY brand_id;


\echo '------------------------------------------------------------'
\echo 'TABLE: Category'
\echo 'This table stores all offer categories available on the platform.'
\echo 'Each row includes a category name and description.'
\echo '------------------------------------------------------------'
SELECT * FROM Category ORDER BY category_id;


\echo '------------------------------------------------------------'
\echo 'TABLE: Offer'
\echo 'This table contains all offers created by merchants.'
\echo 'Each row includes discount info, validity dates, redemption'
\echo 'limits, and merchant ownership.'
\echo '------------------------------------------------------------'
SELECT * FROM Offer ORDER BY offer_id;


\echo '------------------------------------------------------------'
\echo 'TABLE: Payment_method'
\echo 'This table lists all customer payment methods.'
\echo 'Each row links one method to exactly one customer.'
\echo '------------------------------------------------------------'
SELECT * FROM Payment_method ORDER BY method_id;


\echo '------------------------------------------------------------'
\echo 'TABLE: Loyalty_Account'
\echo 'This table stores all loyalty accounts linked to payment methods.'
\echo 'Each row includes the points balance and expiry date.'
\echo '------------------------------------------------------------'
SELECT * FROM Loyalty_Account ORDER BY method_id;


\echo '------------------------------------------------------------'
\echo 'TABLE: Card'
\echo 'This table stores all card-based payment methods.'
\echo 'Each row includes card number, network, owner info, and PIN.'
\echo '------------------------------------------------------------'
SELECT * FROM Card ORDER BY method_id;


\echo '------------------------------------------------------------'
\echo 'TABLE: OfferCategory'
\echo 'This associative table links offers to the categories they'
\echo 'belong to (many-to-many relationship).'
\echo '------------------------------------------------------------'
SELECT * FROM OfferCategory ORDER BY offer_id, category_id;


\echo '------------------------------------------------------------'
\echo 'TABLE: CategoryBrand'
\echo 'This associative table links categories to brands'
\echo '(many-to-many relationship).'
\echo '------------------------------------------------------------'
SELECT * FROM CategoryBrand ORDER BY category_id, brand_id;


\echo '------------------------------------------------------------'
\echo 'TABLE: Gift'
\echo 'This table stores gifted offers, including the sender,'
\echo 'receiver, and offer gifted.'
\echo 'Each row represents one gifting transaction.'
\echo '------------------------------------------------------------'
SELECT * FROM Gift ORDER BY gift_id;


\echo '------------------------------------------------------------'
\echo 'TABLE: Redemption'
\echo 'This table contains all customer redemption events.'
\echo 'Each row represents one redemption, including which merchant'
\echo 'it belongs to, how much the customer saved, the date of the'
\echo 'redemption, and the status (pending/completed/cancelled).'
\echo '------------------------------------------------------------'
SELECT * FROM Redemption ORDER BY rid;


\echo '------------------------------------------------------------'
\echo 'TABLE: Save'
\echo 'This table stores which offers each customer has saved.'
\echo 'Each row indicates that a particular customer has saved'
\echo 'a particular offer for later use.'
\echo '------------------------------------------------------------'
SELECT * FROM Save ORDER BY offer_id, customer_id;


\echo '------------------------------------------------------------'
\echo 'This is everything from the database.'
\echo '------------------------------------------------------------'
