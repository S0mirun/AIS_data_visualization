module collision
    implicit none
    double precision, parameter :: pi  = 4.0d0 * datan(1.0d0)
    contains
    
    subroutine collision_detecton_points(x_detect_point, y_detect_point, lpp, breadth, &
        & x_pos_midship, u_velo,  y_pos_midship, vm_velo, heading,&
        & point_of_collision, longi_margin_max_long, longi_margin_max_short, longi_margin_min, &
        & width_margin_max, width_margin_min, &
        & upper_lim_speed_margin, lower_lim_speed_margin) 
    ! ship perticular and state
    double precision, INTENT(IN):: lpp, breadth, x_pos_midship, u_velo, y_pos_midship, vm_velo, heading
    ! parameter of collision detection point  
    integer, INTENT(IN) :: point_of_collision  !! number of point of collision detection
    double precision, intent(in) :: longi_margin_max_long 
    double precision, intent(in) :: longi_margin_max_short 
    double precision, intent(in) :: longi_margin_min 
    double precision, intent(in) :: width_margin_max 
    double precision, intent(in) :: width_margin_min
    double precision, intent(in) :: upper_lim_speed_margin 
    double precision, intent(in) :: lower_lim_speed_margin  
    double precision :: U_ship
    double precision :: argument_angle(point_of_collision)
    double precision :: semi_major_axis, semi_minor_axis, x_headingzero(point_of_collision), y_headingzero(point_of_collision)
    double precision,intent(out) :: x_detect_point(point_of_collision), y_detect_point(point_of_collision)
    
    ! computation parameter
    integer :: j

    call linspace(0.0d0, 2.0d0*pi, argument_angle)

    U_ship = sqrt(u_velo**2.0d0 + vm_velo**2.0d0)
    !!!! collision detection for teardrop ellipse
    do j = 1, point_of_collision           
        if (U_ship >= lower_lim_speed_margin)then
            if (u_velo >= 0.0d0)then       ! for foward motion, long side of major axis is bow side
                if (0.0d0 <= argument_angle(j) .and. argument_angle(j) <= pi/2.0d0) then  ! stbd front
                   semi_major_axis = longi_margin_min + (U_ship - lower_lim_speed_margin) * &
                    &(longi_margin_max_long-longi_margin_min)/(upper_lim_speed_margin-lower_lim_speed_margin)
                   x_headingzero(j) =  (lpp/2.d0 + lpp * min(semi_major_axis, longi_margin_max_long)) * cos(argument_angle(j))
                elseif (3.0d0/2.0d0*pi <= argument_angle(j) .and. argument_angle(j) <= 2.0d0 * pi)then ! port front
                   semi_major_axis = longi_margin_min + (U_ship - lower_lim_speed_margin) * & 
                    &(longi_margin_max_long-longi_margin_min)/(upper_lim_speed_margin-lower_lim_speed_margin)
                   x_headingzero(j) =  (lpp/2.d0 + lpp * min(semi_major_axis, longi_margin_max_long)) * cos(argument_angle(j))
                else ! for foward motion, short side of major axis is transom side
                   semi_major_axis = longi_margin_min + (U_ship - lower_lim_speed_margin) *  &
                    &(longi_margin_max_short-longi_margin_min)/(upper_lim_speed_margin-lower_lim_speed_margin)
                   x_headingzero(j) =  (lpp/2.d0 + lpp * min(semi_major_axis, longi_margin_max_short)) * cos(argument_angle(j))
                end if
            else  ! for astern motion, long side of major axis is transom side
                if (pi/2.0d0 <= argument_angle(j) .and. argument_angle(j) <=pi*3.0d0/2.0d0)then 
                   semi_major_axis = longi_margin_min + (U_ship - lower_lim_speed_margin) * &
                    & (longi_margin_max_long-longi_margin_min)/(upper_lim_speed_margin-lower_lim_speed_margin)
                   x_headingzero(j) =  (lpp/2.d0 + lpp * min(semi_major_axis, longi_margin_max_long)) * cos(argument_angle(j))
                else  ! for astern motion, short side of major axis is bow side
                   semi_major_axis = longi_margin_min + (U_ship - lower_lim_speed_margin) * &
                    & (longi_margin_max_short-longi_margin_min)/(upper_lim_speed_margin-lower_lim_speed_margin)
                   x_headingzero(j) =  (lpp/2.d0 + lpp * min(semi_major_axis, longi_margin_max_short)) * cos(argument_angle(j))
                end if
            end if
           semi_minor_axis = width_margin_min + (U_ship - lower_lim_speed_margin) * (width_margin_max-width_margin_min)/ &
            & (upper_lim_speed_margin-lower_lim_speed_margin)
           y_headingzero(j) =  (breadth/2.0d0 + lpp * min(semi_minor_axis, width_margin_max)) * sin(argument_angle(j))
        else
           x_headingzero(j)= (lpp/2.0d0 + lpp * longi_margin_min)*cos(argument_angle(j))
           y_headingzero(j)=  (breadth/2.0d0 + lpp * width_margin_min)*sin(argument_angle(j))
        end if
       x_detect_point(j) = x_headingzero(j) * cos(heading) - y_headingzero(j) * sin(heading) + x_pos_midship
       y_detect_point(j) = x_headingzero(j) * sin(heading) + y_headingzero(j) * cos(heading) + y_pos_midship
    end do
    end subroutine collision_detecton_points


    subroutine Cal_Pen_to_Berth( logical_pen, pen_value, Num_land, Num_point_in_land, x_land, y_land, &
        & X_on_board, Y_on_board, Num_land_max, land_point_max)
        implicit none
        integer, intent(in) :: Num_land,Num_land_max, land_point_max
        integer, intent(in) :: Num_point_in_land(1:Num_land_max)
        double precision, intent(in) :: x_land(1:Num_land_max,1: land_point_max), y_land(1:Num_land_max,1: land_point_max)
        double precision, intent(in) :: X_on_board, Y_on_board
        double precision, intent(out) :: pen_value( Num_land_max )
        logical, intent(out) :: logical_pen( Num_land_max )
        ! temporary use
        double precision::theta,dx1,dy1,dx2,dy2,r1,r2,cs,sn
        integer :: i, j, j1, j2
        double precision :: vec_x_AB, vec_y_AB, vec_x_AP, vec_y_AP, r_AB, r_AP, outor_product, Length_inbtw
        double precision :: vec_x_BA, vec_y_BA, vec_x_BP, vec_y_BP, r_BP
        double precision :: inner_product_AB_AP, inner_product_BA_BP, product_inner_product
        double precision,parameter::threshold=1.0D-10
        double precision, parameter :: pi  = 4.0d0 * datan(1.0d0)
        !
        !   Initilization
        pen_value( : ) = 0.0d0
        logical_pen( : ) = .false.
        !
        do i = 1, Num_land
            theta = 0.0D0
            do j = 1, Num_point_in_land( i )
                j1 = j
                j2 = j+1
                if( j1 == Num_point_in_land(i) )j2 = 1
                dx1 = x_land( i, j1 )- X_on_board
                dy1 = y_land( i, j1 )- Y_on_board
                dx2 = x_land( i, j2 )- X_on_board
                dy2 = y_land( i, j2 )- Y_on_board
                r1 = sqrt( dx1 * dx1 + dy1 * dy1 )
                r2 = sqrt( dx2 * dx2 + dy2 * dy2 )
                if( threshold < r1 .and. threshold < r2 )then
                    cs = ( dx1 * dx2 + dy1 * dy2 ) / r1 / r2 !inner product
                    sn = ( dx1 * dy2 - dx2 * dy1 ) / r1 / r2 !outer product
                    theta = theta + atan2( sn, cs ) / pi * 180.0D0
                else
                    theta = theta
                end if
            end do
            if( threshold < abs( theta ) )then
                logical_pen( i ) = .true.
            end if
        end do
        !
        !   In the case of penetration, the length of penetration is calculated.
        !
        do i = 1, Num_land
            if( logical_pen( i ) )then
                pen_value( i ) = 1.0d50
                do j = 1, Num_point_in_land( i )
                    j1 = j
                    j2 = j+1
                    if( j1 == Num_point_in_land(i) )j2 = 1                    
                    !
                    !   Calculation of penetration
                    !   
                    !   The length between point P and vector B
                    !   Use cross product of vector AP and AB)
                    !
                    !   step 1: Caculate area of parallelogram
                    vec_x_AB = x_land( i, j2 ) - x_land( i, j1 )
                    vec_y_AB = y_land( i, j2 ) - y_land( i, j1 )
                    vec_x_AP = X_on_board - x_land( i, j1 )
                    vec_y_AP = Y_on_board - y_land( i, j1 )
                    r_AB = sqrt( vec_x_AB ** 2 + vec_y_AB ** 2 )
                    r_AP = sqrt( vec_x_AP ** 2 + vec_y_AP ** 2 )
                    outor_product = vec_x_AB * vec_y_AP - vec_x_AP * vec_y_AB
                    !   step 2: Caculate hight from area and length of AB of parallelogram
                    if(outor_product/=0.0d0)then 
                        Length_inbtw = abs( outor_product ) / r_AB
                    else
                        Length_inbtw=0.0d0
                    endif
                                    
                    
                    !線分ABと点PのAB・AP及びBA・BPの2つの内積を計算し、その積が負であれば、距離APもしくは距離BPの小さい方を採用する。
                    vec_x_BA = - x_land( i, j2 ) + x_land( i, j1 )
                    vec_y_BA = - y_land( i, j2 ) + y_land( i, j1 )
                    vec_x_BP = X_on_board - x_land( i, j2 )
                    vec_y_BP = Y_on_board - y_land( i, j2 )
                    r_BP = sqrt( vec_x_BP ** 2 + vec_y_BP ** 2 )
                    
                    inner_product_AB_AP = vec_x_AB * vec_x_AP + vec_y_AB * vec_y_AP
                    inner_product_BA_BP = vec_x_BA * vec_x_BP + vec_y_BA * vec_y_BP
                    product_inner_product = inner_product_AB_AP * inner_product_BA_BP
                    if( product_inner_product < 0.0d0 )then
                        Length_inbtw =  min( r_AP, r_BP )
                    end if                                              
                    !
                    if( Length_inbtw <= pen_value( i ) )pen_value( i ) = Length_inbtw
                    !
                end do
            end if
        end do
        !
        end subroutine Cal_Pen_to_Berth

     ! Generates evenly spaced numbers from `from` to `to` (inclusive).
    !
    ! Inputs:
    ! -------
    !
    ! from, to : the lower and upper boundaries of the numbers to generate
    !
    ! Outputs:
    ! -------
    !
    ! array : Array of evenly spaced numbers
    !
    subroutine linspace(from, to, array)
        double precision, intent(in) :: from, to
        double precision, intent(out) :: array(:)
        double precision :: range
        integer :: n, i
        n = size(array)
        range = to - from
    
        if (n == 0) return
    
        if (n == 1) then
            array(1) = from
            return
        end if
    
    
        do i=1, n
            array(i) = from + range * (i - 1) / (n - 1)
        end do
    end subroutine
    
end module collision
