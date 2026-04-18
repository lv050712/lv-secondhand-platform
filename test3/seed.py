from app import create_app
from app.extensions import db
from app.models.user import User
from app.models.item import Item
from app.models.interaction import Wishlist, Message, Order

app = create_app()

with app.app_context():
    db.drop_all()
    db.create_all()

    demo_user = User(
        student_id='2024001',
        username='张同学',
        campus_name='北校区',
        avatar_url='img/avatar1.svg',
        bio='热爱学习，喜欢读书和运动',
        gender='male',
        school='驻马店职业技术学院'
    )
    demo_user.set_password('123456')
    db.session.add(demo_user)

    demo_user2 = User(
        student_id='2024002',
        username='李同学',
        campus_name='南校区',
        avatar_url='img/avatar3.svg',
        bio='数码爱好者，闲置回血',
        gender='female',
        school='驻马店职业技术学院'
    )
    demo_user2.set_password('123456')
    db.session.add(demo_user2)

    db.session.flush()

    items = [
        Item(
            seller_id=demo_user.id,
            title='高等数学同济第七版上下册',
            description='大一高数教材，上下两册，9成新无笔记无划线。附赠课后习题答案小册子。北校区图书馆面交。',
            price=68.00,
            sell_price=15.00,
            category='教材',
            course_name='高等数学A',
            condition='9新',
            images=['img/book.svg'],
            trade_spot='北校区 图书馆',
            status='在售'
        ),
        Item(
            seller_id=demo_user2.id,
            title='iPad Air 4 64G 绿色',
            description='大二买的，平时只用来记笔记看网课，无磕碰划痕，屏幕贴膜一直带着保护壳。配原装充电器和Apple Pencil 2代。',
            price=4799.00,
            sell_price=2200.00,
            category='数码',
            condition='99新',
            images=['img/digital.svg'],
            trade_spot='南校区 一食堂',
            status='在售'
        ),
        Item(
            seller_id=demo_user.id,
            title='宿舍小台灯 护眼LED',
            description='夹子式台灯，三档调光，护眼不刺眼。用了一学期，毕业转手。原价59，现价20。',
            price=59.00,
            sell_price=20.00,
            category='生活',
            condition='9新',
            images=['img/life.svg'],
            trade_spot='北校区 图书馆',
            status='在售'
        ),
    ]

    for item in items:
        db.session.add(item)

    db.session.commit()

    print('数据库已重置并插入演示数据:')
    print(f'  用户: {demo_user.username} (学号: {demo_user.student_id}, 密码: 123456)')
    print(f'  用户: {demo_user2.username} (学号: {demo_user2.student_id}, 密码: 123456)')
    print(f'  商品: {len(items)} 条')
    print('  订单: 0 条')
    print('  消息: 0 条')
