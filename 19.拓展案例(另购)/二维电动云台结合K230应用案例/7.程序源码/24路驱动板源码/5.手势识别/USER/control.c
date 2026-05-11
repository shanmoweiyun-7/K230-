#include "control.h"
#include "kalman.h"
#include "AllHeader.h"
#include "bsp_usart.h"
#include "pid.h"
#include "kalman.h"

int16_t pwm_init[5][2] = {0};
uint8_t pwm_init_step = 0;
uint8_t mode_flag = 0;
uint16_t rec_step_p[1][2]= {0};
uint16_t rec_hand[1][4] = {0};
uint8_t step_flag = 0;


int abs(int x)
{
	int y;
	if(y < 0) y = -y; 
	return y;
}

void set_target(float x, float y)
{
    x_pid.Target = x;
    y_pid.Target = y;
}



void mode_1pro()
{

		TIM_ITConfig(TIM1,TIM_IT_Update, ENABLE);//关闭pwm自动装
	 TIM_Cmd(TIM4, ENABLE); // 关闭pid计算
		USART_Cmd(USART3, ENABLE);
		get_hand();
		


	if(mode_flag == 0 && rec_hand[0][1] ==1){
		USART_Cmd(USART3, DISABLE);
		go_to_point(0, 0, 400, 0);
		
		go_to_point(400, 0, 0, 0);
		TIM_ITConfig(TIM1,TIM_IT_Update, DISABLE);//关闭pwm自动装
	 TIM_Cmd(TIM4, DISABLE); // 关闭pid计算
		rec_hand[0][1] =0;

	
	
	
	}

	 if(mode_flag == 0 && rec_hand[0][3] ==1){
		USART_Cmd(USART3, DISABLE);
	go_to(0, 0, 400, 0);
	go_to(400, 0, 0, 0);
		  TIM_ITConfig(TIM1,TIM_IT_Update, DISABLE);//关闭pwm自动装
	 TIM_Cmd(TIM4, DISABLE); // 关闭pid计算
		 rec_hand[0][3] =0;

	
	}
 if(mode_flag == 0 && rec_hand[0][2] ==1){
		USART_Cmd(USART3, DISABLE);
		go_to_point(0, 0, 0, 400);

	 go_to_point(0, 400, 0, 0);
		
	 TIM_ITConfig(TIM1,TIM_IT_Update, DISABLE);//关闭pwm自动装
	 TIM_Cmd(TIM4, DISABLE); // 关闭pid计算
		 rec_hand[0][2] =0;

	
	

	}
		 if(mode_flag == 0 && rec_hand[0][0] ==1){
			USART_Cmd(USART3, DISABLE);
		go_to(0, 0, 0, 300);
		go_to(0, 300, 0, 0);
			  TIM_ITConfig(TIM1,TIM_IT_Update, DISABLE);//关闭pwm自动装
	 TIM_Cmd(TIM4, DISABLE); // 关闭pid计算
		rec_hand[0][0] =0;

		}
}



void go_to_point(uint16_t now_x, uint16_t now_y, uint16_t targ_x, uint16_t targ_y)
{
    uint16_t i;
    float step_num = 100;/* 250步 */
    float step_x, step_y; /* 步进值  */
    float going_x = now_x, going_y = now_y; /* 当前目标值*/
    
    step_x = (targ_x - now_x) / step_num;
    step_y = (targ_y - now_y) / step_num;

    for(i = 0; i < step_num;){

			kfp_x.source = step_x;
			kfp_y.source = step_y;
			kfp_x.out = KalmanFilter(&kfp_x, kfp_x.source);
			kfp_y.out = KalmanFilter(&kfp_y, kfp_y.source);
	
			i++;
			going_x += kfp_x.out;
      going_y += kfp_y.out;
				
      set_target(going_x, going_y); 

    }
}

void go_to(uint16_t now_x, uint16_t now_y, uint16_t targ_x, uint16_t targ_y)
{
    uint16_t i;
    float step_num = 100;/* 250步 */
    float step_x, step_y; /* 步进值  */
    float going_x = now_x, going_y = now_y; /* 当前目标值*/
    
    step_x = (targ_x - now_x) / step_num;
    step_y = (targ_y - now_y) / step_num;

    for(i = 0; i < step_num;i++){

			
        
			kfp_x.source = step_x;
			kfp_y.source = step_y;
			kfp_x.out = KalmanFilter(&kfp_x, kfp_x.source);
			kfp_y.out = KalmanFilter(&kfp_y, kfp_y.source);
	
		
			going_x += kfp_x.out;
      going_y += kfp_y.out;
				
      set_target(-going_x, -going_y); 

    }
}




uint8_t get_active()
{
uint8_t lable ,ret=0;
	if(DataDecode2(&Uart3_RingBuff,&lable) == 0){ 
		 if(lable == 0x00){
				rec_step_p[0][0] =1;
		 }
		 
		 else if(lable ==0xff){
			 rec_step_p[0][1] =1;
	
		 }
	}

return ret;
}



uint8_t get_hand()
{
uint8_t lable ,ret=0;
	if(DataDecode2(&Uart3_RingBuff,&lable) == 0){ 
		 if(lable == 0x00){
				rec_hand[0][0] = 1;
		 }
		 
		 else if(lable == 0x11){
			 rec_hand[0][1] = 1;
			 
		 }
			else if(lable == 0x22){
			
			rec_hand[0][2] = 1;
			
			}
			
			else if(lable == 0xff){
			
			rec_hand[0][3] = 1;
			
			}
	
	}

return ret;
}
uint8_t get_point2_p()   //处理坐标函数
{
	uint8_t lable, load_1, load_2 ,load_3 ,ret=0;
	if(DataDecode1(&Uart3_RingBuff,&lable, &load_1, &load_2,&load_3) == 0){
	 if(lable == 0x00){
			rec_step_p[0][0] = load_1 + load_2 + load_3 ;

		} else if(lable == 0xff){
			
			rec_step_p[0][1] = load_1 + load_2 + load_3 ;

		} 

	return ret;
}
}
