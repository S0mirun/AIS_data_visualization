module delay
    implicit none
    double precision, parameter :: pi = 4.0d0*datan(1.0d0);

contains
    subroutine delay_rudder_angle(rudder_angle_direction, rudder_angle_temp, time_step_size)
        implicit none
        double precision, intent(in) :: rudder_angle_direction, time_step_size
        double precision :: rudder_angle_temp
        double precision :: max_angle_V = 4.150d0 * pi / 180.0d0! 4.15[deg/s]

        if (abs(rudder_angle_direction - rudder_angle_temp) < max_angle_V * time_step_size ) then
            rudder_angle_temp = rudder_angle_direction
        else 
            rudder_angle_temp = rudder_angle_temp + sign(max_angle_V * time_step_size, rudder_angle_direction - rudder_angle_temp)
        endif
    end subroutine delay_rudder_angle
    subroutine delay_n_prop(n_prop_direction, n_prop_temp, time_step_size)
        implicit none
        double precision, intent(in) :: n_prop_direction, time_step_size
        double precision :: n_prop_temp
        double precision :: max_change_V = 0.350d0 ! 0.35[rps/s]

        if (abs(n_prop_direction - n_prop_temp) < max_change_V * time_step_size ) then
            n_prop_temp = n_prop_direction
        else 
            n_prop_temp = n_prop_temp + &
            & sign(max_change_V * time_step_size, n_prop_direction - n_prop_temp)
        endif
    end subroutine delay_n_prop
end module delay