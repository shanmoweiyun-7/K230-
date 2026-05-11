#include "AllHeader.h"
#include "pid.h"
#include "kalman.h"
#include "control.h"

u8 grop = 0;
float version = 1.1;


int main(void)
{	

	double x_p = -0000001.20, x_i = -0.00020, x_d = -00000.5000, y_p =0001.5, y_i =0.00020, y_d = 00.5000;//追踪



		bsp_init();//再进行硬件初始化 


	  Kalman_Init(&kfp_x);
    Kalman_Init(&kfp_y);
		pid_param_init(&x_pid);
    pid_param_init(&y_pid);
		set_pid_param(&y_pid, y_p, y_i, y_d);
		set_pid_param(&x_pid, x_p, x_i, x_d);

		TIM_ITConfig(TIM1,TIM_IT_Update, ENABLE);//关闭pwm自动装

	 TIM_Cmd(TIM4, ENABLE); // 关闭pid计算

	while (1)
	{
		mode_1();


	}
 								    
}


