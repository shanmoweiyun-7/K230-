//K230 -> Borad     4Way Motor Board -> Borad	RGB Light -> Borad
//TXD  -> PA3                   SCL->PB10			 LED  -> PA7
//RXD  -> PA2                   SDA->PB11
#include "AllHeader.h"

#define MOTOR_TYPE 5   //1:520电机 2:310电机 3:测速码盘TT电机 4:TT直流减速电机 5:L型520电机
                       //1:520 motor 2:310 motor 3:speed code disc TT motor 4:TT DC reduction motor 5:L type 520 motor

//修改当前要运行的颜色案例	Modify the color case currently being run
ColorMode color_mode = 1;  //1:巡线、2:跟踪	1: Patrol, 2: Tracking

//选择是否在初始化完成后，小车自主向前走，0为否，1为是(自主避让案例使用)
//Select whether the car moves forward autonomously after initialization is completed, 0 for no, 1 for yes (used in autonomous avoidance cases)
int Car_Auto_Drive = 0;

int main(void)
{		
	//硬件初始化 Hardware Initialization
	BSP_init();
    Set_Motor(MOTOR_TYPE);

	if(Car_Auto_Drive)//K230上电初始化需要时间，等待初始化完成之后再开始前进。	It takes time for K230 to power on and initialize. Wait until the initialization is complete before moving forward.
	{
		delay_ms(1000);delay_ms(1000);delay_ms(1000);delay_ms(1000);delay_ms(1000);delay_ms(1000);delay_ms(1000);delay_ms(1000);delay_ms(1000);delay_ms(1000);
	}
    printf("Init Succeed\r\n");
	while(1)
	{
        Pto_Loop();
        delay_ms(10);
	}
}


